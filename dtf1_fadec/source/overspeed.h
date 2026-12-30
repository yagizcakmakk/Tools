/**
 * @file  overspeed.h
 * @brief Overspeed protection. Works on the raw speed samples, independently of the signal selection and of the fuel control.
 */
#ifndef OVERSPEED_H
#define OVERSPEED_H

#include "eec_types.h"

/** Consecutive cycles above the limit that trip the protection */
#define OVERSPEED_CYCLES (3U)

/** Memory of the overspeed protection */
typedef struct
{
    uint32_t cycles[SPOOL_COUNT]; /**< Consecutive cycles above the limit @range 0 .. OVERSPEED_CYCLES */
    bool     isLatched;           /**< An overspeed was confirmed since the last MODE_OFF @range false, true */
    bool     isCoilOffSeen;       /**< The coil current was off in the last cycle of MODE_OFF @range false, true */
    bool     isTestPassed;        /**< The test was passed since the last MODE_OFF @range false, true */
} overspeed_t;

/**
 * @brief Clears the trip and the test result.
 * @param[out] state memory of the overspeed protection @range Not NULL
 */
void overspeedInit(overspeed_t *state);

/**
 * @brief Checks both spools for overspeed. In MODE_TEST it tests the protection up to the solenoid coil.
 * @param[in,out] state memory of the overspeed protection @range Not NULL
 * @param[in] sensors raw samples, SIGNAL_N1 and SIGNAL_N2 are used @range Any value, also NaN
 * @param[in] mode engine mode at the start of the cycle @range MODE_OFF .. MODE_ABORT
 * @param[in] isCoilOn current flows in the solenoid coil of this channel @range false, true
 * @return true if the overspeed solenoid has to shut off the fuel
 */
bool overspeedUpdate(overspeed_t *state, const sample_t sensors[SIGNAL_COUNT][SENSOR_COUNT], engineMode_t mode, bool isCoilOn);

#endif /* OVERSPEED_H */
