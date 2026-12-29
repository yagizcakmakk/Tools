/**
 * @file  fuel_control.h
 * @brief Fuel flow command: start schedule, N1 control and the limits of N2, ITT and fuel/air ratio.
 */
#ifndef FUEL_CONTROL_H
#define FUEL_CONTROL_H

#include "eec_types.h"

/** Memory of the fuel control */
typedef struct
{
    float32_t fuelFlow; /**< Command of the last cycle, kg/h @range 0.0 .. 600.0 */
    float32_t n1;       /**< N1 of the last cycle, % @range 0.0 .. 130.0 */
    float32_t n2;       /**< N2 of the last cycle, % @range 0.0 .. 130.0 */
    float32_t itt;      /**< ITT of the last cycle, degC @range -60.0 .. 1200.0 */
} fuelState_t;

/**
 * @brief Sets the fuel flow command to zero.
 * @param[out] state memory of the fuel control @range Not NULL
 */
void fuelInit(fuelState_t *state);

/**
 * @brief Calculates the fuel flow command of one cycle.
 * @param[in,out] state memory of the fuel control, holds the new command @range Not NULL
 * @param[in] signals selected signals @range SIGNAL_COUNT elements
 * @param[in] mode current engine mode @range MODE_OFF .. MODE_ABORT
 */
void fuelUpdate(fuelState_t *state, const sample_t signals[SIGNAL_COUNT], engineMode_t mode);

/**
 * @brief Takes over the fuel flow command of the channel in control.
 * @param[in,out] state memory of the fuel control @range Not NULL
 * @param[in] signals selected signals @range SIGNAL_COUNT elements
 * @param[in] fuelFlow command of the other channel, kg/h @range Any value, also NaN
 */
void fuelTrack(fuelState_t *state, const sample_t signals[SIGNAL_COUNT], float32_t fuelFlow);

#endif /* FUEL_CONTROL_H */
