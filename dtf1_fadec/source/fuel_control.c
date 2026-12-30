/**
 * @file  fuel_control.c
 * @brief Fuel flow command: start schedule, N1 control, idle floor and the limits of N2, ITT and fuel/air ratio.
 */
#include "fuel_control.h"

#include "eec_util.h"

/** Fuel flow until light-off, kg/h */
#define FUEL_LIGHT (40.0F)
/** Smallest fuel flow in MODE_RUN, kg/h */
#define FUEL_MIN (50.0F)
/** Largest fuel flow, kg/h */
#define FUEL_MAX (600.0F)
/** N1 demand without a valid thrust lever angle, % */
#define N1_IDLE (28.0F)
/** Largest N1 demand without a valid ITT, % */
#define N1_ITT_LOST_MAX (85.0F)
/** N2 that the control holds at the limit, %. The engine limit is 101 % */
#define N2_LIMIT (100.8F)
/** ITT that the control holds at the limit, degC. The engine limit is 860 degC */
#define ITT_LIMIT (858.0F)
/** N1 that demand and limits must not go below, % */
#define N1_FLOOR (25.0F)
/** N2 that demand and limits must not go below, % */
#define N2_FLOOR (56.0F)
/** Smallest ratio of fuel flow and PS3, kg/h per kPa */
#define RATIO_MIN (0.10F)

/** Fuel flow step per cycle for 1 % N1 error, kg/h */
#define N1_GAIN (0.25F)
/** Fuel flow step per cycle for 1 % N2 error, kg/h */
#define N2_GAIN (1.0F)
/** Fuel flow step per cycle for 1 degC ITT error, kg/h */
#define ITT_GAIN (0.08F)
/** Largest fuel flow step per cycle without a valid PS3, kg/h */
#define STEP_PS3_LOST (1.0F)
/** Fuel flow reduction for 1 % rise of N1, kg/h */
#define N1_DAMPING (16.0F)
/** Fuel flow reduction for 1 % rise of N2, kg/h */
#define N2_DAMPING (10.0F)

/** Points of the N1 demand table */
#define DEMAND_POINTS (5U)
/** Points of the start fuel table */
#define START_POINTS (3U)
/** Points of the largest fuel/air ratio table */
#define RATIO_POINTS (4U)

/** N1 demand (%) over thrust lever angle (deg) */
static const tablePoint_t demandTable[DEMAND_POINTS] = {
    {0.0F, 28.0F}, {20.0F, 50.0F}, {40.0F, 72.0F}, {60.0F, 88.0F}, {78.0F, 100.0F}};

/** Fuel flow in MODE_ACCEL (kg/h) over N2 (%) */
static const tablePoint_t startTable[START_POINTS] = {{20.0F, 45.0F}, {40.0F, 65.0F}, {58.0F, 95.0F}};

/** Largest ratio of fuel flow and PS3 (kg/h per kPa) over N2 (%) */
static const tablePoint_t ratioTable[RATIO_POINTS] = {{50.0F, 0.34F}, {70.0F, 0.40F}, {90.0F, 0.40F}, {100.0F, 0.36F}};

/**
 * @brief Calculates the N1 demand.
 * @param[in] signals selected signals @range SIGNAL_COUNT elements
 * @return N1 demand, %
 */
static float32_t calculateDemand(const sample_t signals[SIGNAL_COUNT])
{
    float32_t demand = N1_IDLE; /* N1 demand, % @range 28.0 .. 100.0 */

    /* LLR-FUEL-005, LLR-FUEL-006 */
    if (signals[SIGNAL_TLA].isValid)
    {
        demand = interpolate(demandTable, DEMAND_POINTS, signals[SIGNAL_TLA].value);
    }

    /* LLR-FUEL-007 */
    if (!signals[SIGNAL_ITT].isValid)
    {
        demand = minValue(demand, N1_ITT_LOST_MAX);
    }
    return demand;
}

/**
 * @brief Calculates the fuel flow step that demand, limits and idle floor ask for.
 *
 * Only the errors are compared. The damping is added later, otherwise the sensor noise would lower the thrust.
 * @param[in] signals selected signals @range SIGNAL_COUNT elements
 * @return fuel flow step of this cycle, kg/h
 */
static float32_t calculateStep(const sample_t signals[SIGNAL_COUNT])
{
    const float32_t n1   = signals[SIGNAL_N1].value;                  /* N1, % @range 0.0 .. 130.0 */
    const float32_t n2   = signals[SIGNAL_N2].value;                  /* N2, % @range 0.0 .. 130.0 */
    float32_t       step = N1_GAIN * (calculateDemand(signals) - n1); /* Fuel flow step, kg/h @range -29.2 .. 56.0 */

    /* LLR-FUEL-008 */
    step = minValue(step, N2_GAIN * (N2_LIMIT - n2));
    if (signals[SIGNAL_ITT].isValid)
    {
        step = minValue(step, ITT_GAIN * (ITT_LIMIT - signals[SIGNAL_ITT].value));
    }

    /* LLR-FUEL-015: a single sensor that reads too high must not stop the engine */
    step = maxValue(step, N1_GAIN * (N1_FLOOR - n1));
    step = maxValue(step, N2_GAIN * (N2_FLOOR - n2));
    return step;
}

/**
 * @brief Calculates the fuel flow command in MODE_RUN.
 * @param[in] state memory of the fuel control with the values of the last cycle @range Not NULL
 * @param[in] signals selected signals @range SIGNAL_COUNT elements
 * @return fuel flow command, kg/h
 */
static float32_t controlThrust(const fuelState_t *state, const sample_t signals[SIGNAL_COUNT])
{
    const float32_t n1   = signals[SIGNAL_N1].value;  /* N1, % @range 0.0 .. 130.0 */
    const float32_t n2   = signals[SIGNAL_N2].value;  /* N2, % @range 0.0 .. 130.0 */
    const float32_t ps3  = signals[SIGNAL_PS3].value; /* PS3, kPa @range 0.0 .. 2500.0 */
    const float32_t step = calculateStep(signals);    /* Fuel flow step, kg/h @range -29.2 .. 56.0 */
    float32_t       fuelFlow;                         /* Fuel flow command, kg/h @range -3410.0 .. 4040.0 */

    /* LLR-FUEL-009 */
    fuelFlow = state->fuelFlow - (N1_DAMPING * (n1 - state->n1)) - (N2_DAMPING * (n2 - state->n2));

    if (signals[SIGNAL_PS3].isValid)
    {
        /* LLR-FUEL-010 */
        fuelFlow = clampValue(fuelFlow + step, RATIO_MIN * ps3, interpolate(ratioTable, RATIO_POINTS, n2) * ps3);
    }
    else
    {
        /* LLR-FUEL-011 */
        fuelFlow = fuelFlow + minValue(step, STEP_PS3_LOST);
    }

    /* LLR-FUEL-012 */
    return clampValue(fuelFlow, FUEL_MIN, FUEL_MAX);
}

/**
 * @brief Stores the speeds for the next cycle.
 * @param[in,out] state memory of the fuel control @range Not NULL
 * @param[in] signals selected signals @range SIGNAL_COUNT elements
 */
static void storeSpeeds(fuelState_t *state, const sample_t signals[SIGNAL_COUNT])
{
    /* LLR-FUEL-013 */
    state->n1 = signals[SIGNAL_N1].value;
    state->n2 = signals[SIGNAL_N2].value;
}

void fuelInit(fuelState_t *state)
{
    /* LLR-FUEL-001 */
    state->fuelFlow = 0.0F;
    state->n1       = 0.0F;
    state->n2       = 0.0F;
}

void fuelUpdate(fuelState_t *state, const sample_t signals[SIGNAL_COUNT], engineMode_t mode)
{
    switch (mode)
    {
        case MODE_LIGHT:
            /* LLR-FUEL-003 */
            state->fuelFlow = FUEL_LIGHT;
            break;

        case MODE_ACCEL:
            /* LLR-FUEL-004 */
            state->fuelFlow = interpolate(startTable, START_POINTS, signals[SIGNAL_N2].value);
            break;

        case MODE_RUN:
            /* LLR-FUEL-005 .. LLR-FUEL-012 */
            state->fuelFlow = controlThrust(state, signals);
            break;

        default:
            /* LLR-FUEL-002: no fuel in MODE_OFF, MODE_TEST, MODE_CRANK, MODE_ABORT and undefined modes */
            state->fuelFlow = 0.0F;
            break;
    }
    storeSpeeds(state, signals);
}

void fuelTrack(fuelState_t *state, const sample_t signals[SIGNAL_COUNT], float32_t fuelFlow)
{
    /* LLR-FUEL-014 */
    state->fuelFlow = clampValue(fuelFlow, 0.0F, FUEL_MAX);
    storeSpeeds(state, signals);
}
