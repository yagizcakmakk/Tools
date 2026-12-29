/**
 * @file  signal_select.h
 * @brief Checks the two sensors of every signal and selects the value that the control uses.
 */
#ifndef SIGNAL_SELECT_H
#define SIGNAL_SELECT_H

#include "eec_types.h"
#include "eec_util.h"

/** Memory of one sensor */
typedef struct
{
    float32_t      lastSample; /**< Last accepted sample @range Unit of the signal */
    faultCounter_t fault;      /**< Sensor fault @range See faultCounter_t */
} sensorState_t;

/** Memory of one signal */
typedef struct
{
    sensorState_t  sensors[SENSOR_COUNT]; /**< Own and cross sensor @range See sensorState_t */
    faultCounter_t disagreement;          /**< The sensors differ by more than the tolerance @range See faultCounter_t */
    float32_t      value;                 /**< Last selected value @range Unit of the signal */
} signalState_t;

/**
 * @brief Treats all sensors as faulty until each has delivered good samples for 1 s.
 * @param[out] states memory of all signals @range SIGNAL_COUNT elements
 */
void signalInit(signalState_t states[SIGNAL_COUNT]);

/**
 * @brief Checks all sensor samples of one cycle and selects the signals.
 * @param[in,out] states memory of all signals @range SIGNAL_COUNT elements
 * @param[in] sensors samples of this cycle @range Any value, also NaN
 * @param[in] isEngineOff the engine is in MODE_OFF, sensors may qualify without a comparison @range false, true
 * @param[out] signals selected signals @range SIGNAL_COUNT elements
 */
void signalUpdate(signalState_t states[SIGNAL_COUNT], const sample_t sensors[SIGNAL_COUNT][SENSOR_COUNT], bool isEngineOff,
                  sample_t signals[SIGNAL_COUNT]);

#endif /* SIGNAL_SELECT_H */
