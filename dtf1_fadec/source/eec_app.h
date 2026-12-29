/**
 * @file  eec_app.h
 * @brief Entry points of the DTF-1 EEC application software.
 */
#ifndef EEC_APP_H
#define EEC_APP_H

#include "eec_types.h"
#include "engine_mode.h"
#include "fuel_control.h"
#include "overspeed.h"
#include "signal_select.h"

/** Memory of the whole application software of one channel */
typedef struct
{
    signalState_t signals[SIGNAL_COUNT]; /**< Signal selection @range See signalState_t */
    overspeed_t   overspeed;             /**< Overspeed protection @range See overspeed_t */
    modeState_t   mode;                  /**< Engine mode @range See modeState_t */
    fuelState_t   fuel;                  /**< Fuel control @range See fuelState_t */
    channelData_t ownData;               /**< Data sent to the other channel in the last cycle @range See channelData_t */
    bool          isChannelA;            /**< This is channel A @range false, true */
    bool          isFuelValveFaulty;     /**< The fuel valve did not follow since the last MODE_OFF @range false, true */
} eecApp_t;

/**
 * @brief Prepares the application software. Is called once after power-up.
 * @param[out] app memory of the application software @range Not NULL
 * @param[in] isChannelA channel identification from the wiring @range false, true
 */
void eecAppInit(eecApp_t *app, bool isChannelA);

/**
 * @brief Does one cycle of the application software. Is called every 10 ms.
 * @param[in,out] app memory of the application software @range Not NULL
 * @param[in] inputs inputs of this cycle @range Not NULL
 * @param[out] outputs outputs of this cycle @range Not NULL
 */
void eecAppStep(eecApp_t *app, const eecInputs_t *inputs, eecOutputs_t *outputs);

#endif /* EEC_APP_H */
