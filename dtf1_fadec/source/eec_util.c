/**
 * @file  eec_util.c
 * @brief Range check, limiting, table interpolation and fault confirmation used by all modules.
 */
#include "eec_util.h"

bool isInRange(float32_t value, float32_t min, float32_t max)
{
    /* LLR-COMMON-001 */
    return (value >= min) && (value <= max);
}

float32_t clampValue(float32_t value, float32_t min, float32_t max)
{
    /* LLR-COMMON-002, LLR-COMMON-003 */
    float32_t result = min; /* Limited value */

    if (value > max)
    {
        result = max;
    }
    else if (value > min)
    {
        result = value;
    }
    else
    {
        /* Below the range or NaN: min */
    }
    return result;
}

float32_t minValue(float32_t a, float32_t b)
{
    /* LLR-COMMON-004 */
    float32_t result = b; /* Smaller value */

    if (a < b)
    {
        result = a;
    }
    return result;
}

float32_t maxValue(float32_t a, float32_t b)
{
    /* LLR-COMMON-011 */
    float32_t result = b; /* Larger value */

    if (a > b)
    {
        result = a;
    }
    return result;
}

float32_t interpolate(const tablePoint_t table[], uint32_t count, float32_t x)
{
    /* LLR-COMMON-005, LLR-COMMON-006 */
    float32_t y = table[0].y; /* Result, final after the last section that starts below x */

    for (uint32_t i = 1U; i < count; i++)
    {
        const tablePoint_t *start = &table[i - 1U]; /* Start of the section */
        const tablePoint_t *end   = &table[i];      /* End of the section */

        if (x > start->x)
        {
            const float32_t part = (minValue(x, end->x) - start->x) / (end->x - start->x); /* Position in the section @range 0.0 .. 1.0 */

            y = start->y + (part * (end->y - start->y));
        }
    }
    return y;
}

void faultCounterUpdate(faultCounter_t *counter, bool isFaulty)
{
    if (isFaulty)
    {
        /* LLR-COMMON-007, LLR-COMMON-008 */
        if (counter->count < (FAULT_COUNT_MAX - FAULT_COUNT_STEP))
        {
            counter->count += FAULT_COUNT_STEP;
        }
        else
        {
            counter->count       = FAULT_COUNT_MAX;
            counter->isConfirmed = true;
        }
    }
    else
    {
        /* LLR-COMMON-009, LLR-COMMON-010 */
        if (counter->count > 1U)
        {
            counter->count--;
        }
        else
        {
            counter->count       = 0U;
            counter->isConfirmed = false;
        }
    }
}
