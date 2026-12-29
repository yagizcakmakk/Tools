/**
 * @file  signal_select.c
 * @brief Checks the two sensors of every signal and selects the value that the control uses.
 */
#include "signal_select.h"

/** Limits of one signal */
typedef struct
{
    float32_t min;            /**< Smallest possible value @range Unit of the signal */
    float32_t max;            /**< Largest possible value @range Unit of the signal */
    float32_t stepMax;        /**< Largest possible change between two cycles @range Unit of the signal */
    float32_t tolerance;      /**< Largest normal difference of the two sensors @range Unit of the signal */
    bool      isHighSelected; /**< true: the higher sensor is used, false: the lower one @range false, true */
} signalLimits_t;

/** Limits of all signals, in the order of SIGNAL_x */
static const signalLimits_t signalLimits[SIGNAL_COUNT] = {
    {0.0F, 130.0F, 3.0F, 3.0F, true},        /* SIGNAL_N1 */
    {0.0F, 130.0F, 3.0F, 3.0F, true},        /* SIGNAL_N2 */
    {-60.0F, 1200.0F, 20.0F, 40.0F, true},   /* SIGNAL_ITT */
    {10.0F, 2500.0F, 100.0F, 50.0F, false},  /* SIGNAL_PS3 */
    {-2.0F, 82.0F, 10.0F, 3.0F, false}       /* SIGNAL_TLA */
};

/**
 * @brief Checks one sample and updates the fault of its sensor.
 * @param[in,out] sensor memory of the sensor @range Not NULL
 * @param[in] sample sample of this cycle @range Any value, also NaN
 * @param[in] limits limits of the signal @range Element of signalLimits
 * @param[in] selected last selected value of the signal @range Unit of the signal
 * @param[in] isEngineOff the engine is in MODE_OFF @range false, true
 * @return true if the sample may be used in this cycle
 */
static bool checkSample(sensorState_t *sensor, const sample_t *sample, const signalLimits_t *limits, float32_t selected,
                        bool isEngineOff)
{
    float32_t reference = sensor->lastSample; /* Expected value @range Unit of the signal */
    float32_t window    = limits->stepMax;    /* Allowed distance from the expected value @range Unit of the signal */
    bool      isAccepted;                     /* The sample is plausible @range false, true */

    /* LLR-SIGNAL-003 */
    if (sensor->fault.isConfirmed)
    {
        reference = selected;
        window    = limits->tolerance;
    }

    /* LLR-SIGNAL-002, LLR-SIGNAL-004 */
    isAccepted = sample->isValid && isInRange(sample->value, limits->min, limits->max)
                 && (isEngineOff || isInRange(sample->value, reference - window, reference + window));
    if (isAccepted)
    {
        sensor->lastSample = sample->value;
    }

    /* LLR-SIGNAL-005 */
    faultCounterUpdate(&sensor->fault, !isAccepted);
    return isAccepted && (!sensor->fault.isConfirmed);
}

/**
 * @brief Updates one signal.
 * @param[in,out] state memory of the signal @range Not NULL
 * @param[in] samples samples of this cycle @range SENSOR_COUNT elements
 * @param[in] limits limits of the signal @range Element of signalLimits
 * @param[in] isEngineOff the engine is in MODE_OFF @range false, true
 * @param[out] signal selected signal @range Not NULL
 */
static void updateSignal(signalState_t *state, const sample_t samples[SENSOR_COUNT], const signalLimits_t *limits,
                         bool isEngineOff, sample_t *signal)
{
    const float32_t own   = samples[SENSOR_OWN].value;   /* Own sample @range Unit of the signal */
    const float32_t cross = samples[SENSOR_CROSS].value; /* Cross sample @range Unit of the signal */
    const bool isOwnUsable = checkSample(&state->sensors[SENSOR_OWN], &samples[SENSOR_OWN], limits, state->value,
                                         isEngineOff); /* The own sample may be used @range false, true */
    const bool isCrossUsable = checkSample(&state->sensors[SENSOR_CROSS], &samples[SENSOR_CROSS], limits, state->value,
                                           isEngineOff); /* The cross sample may be used @range false, true */
    bool isDifferent = false; /* Both sensors are usable and too far apart @range false, true */

    if (isOwnUsable && isCrossUsable)
    {
        /* LLR-SIGNAL-006, LLR-SIGNAL-010 */
        isDifferent  = !isInRange(own - cross, -limits->tolerance, limits->tolerance);
        state->value = ((own > cross) == limits->isHighSelected) ? own : cross;
    }
    else if (isOwnUsable)
    {
        /* LLR-SIGNAL-007 */
        state->value = own;
    }
    else if (isCrossUsable)
    {
        /* LLR-SIGNAL-007 */
        state->value = cross;
    }
    else
    {
        /* LLR-SIGNAL-008: the last value is kept */
    }
    faultCounterUpdate(&state->disagreement, isDifferent);

    /* LLR-SIGNAL-009 */
    signal->value   = state->value;
    signal->isValid = !(state->sensors[SENSOR_OWN].fault.isConfirmed && state->sensors[SENSOR_CROSS].fault.isConfirmed);
}

void signalInit(signalState_t states[SIGNAL_COUNT])
{
    /* LLR-SIGNAL-001 */
    for (uint32_t i = 0U; i < SIGNAL_COUNT; i++)
    {
        for (uint32_t j = 0U; j < SENSOR_COUNT; j++)
        {
            states[i].sensors[j].lastSample        = 0.0F;
            states[i].sensors[j].fault.count       = FAULT_COUNT_MAX;
            states[i].sensors[j].fault.isConfirmed = true;
        }
        states[i].disagreement.count       = 0U;
        states[i].disagreement.isConfirmed = false;
        states[i].value                    = 0.0F;
    }
}

void signalUpdate(signalState_t states[SIGNAL_COUNT], const sample_t sensors[SIGNAL_COUNT][SENSOR_COUNT], bool isEngineOff,
                  sample_t signals[SIGNAL_COUNT])
{
    /* LLR-SIGNAL-011 */
    for (uint32_t i = 0U; i < SIGNAL_COUNT; i++)
    {
        updateSignal(&states[i], sensors[i], &signalLimits[i], isEngineOff, &signals[i]);
    }
}
