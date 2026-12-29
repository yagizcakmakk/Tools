/**
 * @file  overspeed.c
 * @brief Overspeed protection. Works on the raw speed samples, independently of the signal selection and of the fuel control.
 */
#include "overspeed.h"

/** Smallest speed of a usable sensor, %. A broken sensor reads 0 % and must not block the trip */
#define SPEED_USABLE_MIN (20.0F)

/** Overspeed limits of N1 and N2, % */
static const float32_t speedLimits[SPOOL_COUNT] = {107.0F, 106.0F};

/** Simulated samples of N1 and N2 for the test, 1 % above the limits */
static const sample_t testSamples[SPOOL_COUNT][SENSOR_COUNT] = {{{108.0F, true}, {108.0F, true}},
                                                                {{107.0F, true}, {107.0F, true}}};

/**
 * @brief Tells whether all usable sensors of a spool are above the limit.
 * @param[in] samples samples of the spool @range SENSOR_COUNT elements
 * @param[in] limit overspeed limit, % @range Element of speedLimits
 * @return true if at least one sensor is usable and all usable sensors are above the limit
 */
static bool isSpoolAboveLimit(const sample_t samples[SENSOR_COUNT], float32_t limit)
{
    uint32_t usableCount = 0U; /* Usable sensors @range 0 .. SENSOR_COUNT */
    uint32_t aboveCount  = 0U; /* Usable sensors above the limit @range 0 .. SENSOR_COUNT */

    /* LLR-OVERSPEED-002, LLR-OVERSPEED-003 */
    for (uint32_t i = 0U; i < SENSOR_COUNT; i++)
    {
        if (samples[i].isValid && (samples[i].value >= SPEED_USABLE_MIN))
        {
            usableCount++;
            if (samples[i].value > limit)
            {
                aboveCount++;
            }
        }
    }
    return (aboveCount > 0U) && (aboveCount == usableCount);
}

void overspeedInit(overspeed_t *state)
{
    /* LLR-OVERSPEED-001 */
    for (uint32_t i = 0U; i < SPOOL_COUNT; i++)
    {
        state->cycles[i] = 0U;
    }
    state->isLatched     = false;
    state->isCoilOffSeen = false;
    state->isTestPassed  = false;
}

bool overspeedUpdate(overspeed_t *state, const sample_t sensors[SIGNAL_COUNT][SENSOR_COUNT], engineMode_t mode, bool isCoilOn)
{
    const bool isTest = (mode == MODE_TEST); /* The test is running @range false, true */
    uint32_t   count  = 0U;                  /* Spools that were above their limits for OVERSPEED_CYCLES @range 0 .. SPOOL_COUNT */

    for (uint32_t i = 0U; i < SPOOL_COUNT; i++)
    {
        /* LLR-OVERSPEED-004, LLR-OVERSPEED-005 */
        if (!isSpoolAboveLimit(isTest ? testSamples[i] : sensors[i], speedLimits[i]))
        {
            state->cycles[i] = 0U;
        }
        else if (state->cycles[i] < OVERSPEED_CYCLES)
        {
            state->cycles[i]++;
        }
        else
        {
            /* The count stays at OVERSPEED_CYCLES */
        }

        if (state->cycles[i] >= OVERSPEED_CYCLES)
        {
            count++;
        }
    }

    if (mode == MODE_OFF)
    {
        /* LLR-OVERSPEED-006 */
        state->isLatched     = false;
        state->isTestPassed  = false;
        state->isCoilOffSeen = !isCoilOn;
    }
    else if (isTest)
    {
        /* LLR-OVERSPEED-007 */
        if ((count == SPOOL_COUNT) && isCoilOn && state->isCoilOffSeen)
        {
            state->isTestPassed = true;
        }
    }
    else if (count > 0U)
    {
        /* LLR-OVERSPEED-008 */
        state->isLatched = true;
    }
    else
    {
        /* No overspeed: the latch keeps its value */
    }

    /* LLR-OVERSPEED-009 */
    return (count > 0U) || state->isLatched;
}
