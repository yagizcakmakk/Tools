/**
 * @file  eec_util.h
 * @brief Range check, limiting, table interpolation and fault confirmation used by all modules.
 */
#ifndef EEC_UTIL_H
#define EEC_UTIL_H

#include "eec_types.h"

/** Added to the fault counter by a faulty cycle: 5 faulty cycles in a row confirm a fault */
#define FAULT_COUNT_STEP (20U)
/** Count that confirms a fault. 100 good cycles bring it back to 0 */
#define FAULT_COUNT_MAX (100U)

/** Point of an interpolation table */
typedef struct
{
    float32_t x; /**< Input, rising strictly from point to point @range Any finite number */
    float32_t y; /**< Output at x @range Any finite number */
} tablePoint_t;

/** Fault confirmation with hysteresis */
typedef struct
{
    uint32_t count;       /**< Rises with faulty and falls with good cycles @range 0 .. FAULT_COUNT_MAX */
    bool     isConfirmed; /**< true from count = FAULT_COUNT_MAX until count = 0 @range false, true */
} faultCounter_t;

/**
 * @brief Tells whether a value lies in a closed range.
 * @param[in] value value to check @range Any, also NaN and infinity
 * @param[in] min lower limit @range Any finite number
 * @param[in] max upper limit @range Any finite number
 * @return true if min <= value <= max, false otherwise and for NaN
 */
bool isInRange(float32_t value, float32_t min, float32_t max);

/**
 * @brief Limits a value to a closed range.
 * @param[in] value value to limit @range Any, also NaN and infinity
 * @param[in] min lower limit, result for NaN @range Any finite number
 * @param[in] max upper limit @range min .. FLT_MAX
 * @return limited value
 */
float32_t clampValue(float32_t value, float32_t min, float32_t max);

/**
 * @brief Returns the smaller of two values.
 * @param[in] a first value @range Any finite number
 * @param[in] b second value @range Any finite number
 * @return smaller value
 */
float32_t minValue(float32_t a, float32_t b);

/**
 * @brief Returns the larger of two values.
 * @param[in] a first value @range Any finite number
 * @param[in] b second value @range Any finite number
 * @return larger value
 */
float32_t maxValue(float32_t a, float32_t b);

/**
 * @brief Interpolates linearly in a table. Outside the table the value of the nearest end point is used.
 * @param[in] table points with rising x @range count points
 * @param[in] count number of points @range 1 .. 8
 * @param[in] x input @range Any, NaN gives the first point
 * @return interpolated y
 */
float32_t interpolate(const tablePoint_t table[], uint32_t count, float32_t x);

/**
 * @brief Counts faulty and good cycles, confirms and clears the fault.
 * @param[in,out] counter fault counter @range Not NULL
 * @param[in] isFaulty true: this cycle is faulty @range false, true
 */
void faultCounterUpdate(faultCounter_t *counter, bool isFaulty);

#endif /* EEC_UTIL_H */
