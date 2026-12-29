/**
 * @file  signal_select.c
 * @brief Checks the two sensors of every signal and selects the value that the control uses.
 */
#include "signal_select.h"

/** Limits of one signal */
typedef struct
{
    float32_t min;                  /**< Smallest possible value @range Unit of the signal */
    float32_t max;                  /**< Largest possible value @range Unit of the signal */
    float32_t stepMax;              /**< Largest possible change between two cycles @range Unit of the signal */
    float32_t tolerance;            /**< Largest normal difference of the two sensors @range Unit of the signal */
    bool      isHighSelected;       /**< true: the higher sensor is used, false: the lower one @range false, true */
    bool      isLostOnDisagreement; /**< true: the signal is lost while the sensors disagree @range false, true */
} signalLimits_t;

/** Limits of all signals, in the order of SIGNAL_x */
static const signalLimits_t signalLimits[SIGNAL_COUNT] = {
    {0.0F, 130.0F, 3.0F, 3.0F, true, false},       /* SIGNAL_N1 */
    {0.0F, 130.0F, 3.0F, 3.0F, true, false},       /* SIGNAL_N2 */
    {-60.0F, 1200.0F, 20.0F, 40.0F, true, false},  /* SIGNAL_ITT */
    {10.0F, 2500.0F, 100.0F, 50.0F, false, true},  /* SIGNAL_PS3 */
    {-2.0F, 82.0F, 10.0F, 3.0F, false, false}      /* SIGNAL_TLA */
};

/**
 * @brief Tells whether a sample could come from a healthy sensor.
 * @param[in] sample sample of this cycle @range Any value, also NaN
 * @param[in] limits limits of the signal @range Element of signalLimits
 * @return true if the sample is valid and in the range of the signal
 */
static bool isPlausible(const sample_t *sample, const signalLimits_t *limits)
{
    /* LLR-SIGNAL-002 */
    return sample->isValid && isInRange(sample->value, limits->min, limits->max);
}

/**
 * @brief Updates the fault of one sensor.
 * @param[in,out] sensor memory of the sensor @range Not NULL
 * @param[in] value sample of this cycle @range Any value, also NaN
 * @param[in] isSamplePlausible result of isPlausible for this sample @range false, true
 * @param[in] stepMax largest possible change between two cycles @range Unit of the signal
 * @param[in] isRequalifying the last sample and an earlier fault do not count @range false, true
 * @return true if the sample may be used in this cycle
 */
static bool updateSensor(sensorState_t *sensor, float32_t value, bool isSamplePlausible, float32_t stepMax, bool isRequalifying)
{
    const float32_t last       = sensor->lastSample; /* Last accepted sample @range Unit of the signal */
    const bool      isStepOk   = isInRange(value, last - stepMax, last + stepMax); /* The change is possible @range false, true */
    const bool      isAccepted = isSamplePlausible /* This is a good cycle @range false, true */
                                 && (isRequalifying || ((!sensor->fault.isConfirmed) && isStepOk));

    /* LLR-SIGNAL-003, LLR-SIGNAL-004 */
    if (isAccepted)
    {
        sensor->lastSample = value;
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
    sensorState_t  *ownSensor        = &state->sensors[SENSOR_OWN];                 /* Own sensor @range Not NULL */
    sensorState_t  *crossSensor      = &state->sensors[SENSOR_CROSS];               /* Cross sensor @range Not NULL */
    const float32_t own              = samples[SENSOR_OWN].value;                   /* Own sample @range Any value, also NaN */
    const float32_t cross            = samples[SENSOR_CROSS].value;                 /* Cross sample @range Any value, also NaN */
    const bool      isOwnPlausible   = isPlausible(&samples[SENSOR_OWN], limits);   /* The own sample is plausible @range false, true */
    const bool      isCrossPlausible = isPlausible(&samples[SENSOR_CROSS], limits); /* The cross sample is plausible @range false, true */
    const bool      isMatching       = isInRange(own - cross, -limits->tolerance, limits->tolerance); /* The samples are close @range false, true */
    bool            isRequalifying;      /* Faulty sensors may become good again @range false, true */
    bool            isOwnUsable;         /* The own sample may be used @range false, true */
    bool            isCrossUsable;       /* The cross sample may be used @range false, true */
    bool            isDifferent = false; /* Both sensors are usable and too far apart @range false, true */

    /* LLR-SIGNAL-004 */
    isRequalifying = isEngineOff
                     || (ownSensor->fault.isConfirmed && crossSensor->fault.isConfirmed && isOwnPlausible && isCrossPlausible
                         && isMatching);
    isOwnUsable   = updateSensor(ownSensor, own, isOwnPlausible, limits->stepMax, isRequalifying);
    isCrossUsable = updateSensor(crossSensor, cross, isCrossPlausible, limits->stepMax, isRequalifying);

    if (isOwnUsable && isCrossUsable)
    {
        /* LLR-SIGNAL-006, LLR-SIGNAL-010 */
        isDifferent  = !isMatching;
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
    signal->isValid = !((ownSensor->fault.isConfirmed && crossSensor->fault.isConfirmed)
                        || (limits->isLostOnDisagreement && state->disagreement.isConfirmed));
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
