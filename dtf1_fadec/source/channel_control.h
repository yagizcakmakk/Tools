/**
 * @file  channel_control.h
 * @brief Health of this channel and the decision which channel drives the actuators.
 */
#ifndef CHANNEL_CONTROL_H
#define CHANNEL_CONTROL_H

#include "eec_types.h"

/**
 * @brief Derives the health of this channel from its fault word.
 * @param[in] faults fault word, see FAULT_BIT_x @range 0 .. 0x00FFFFFF
 * @return HEALTH_GOOD, HEALTH_DEGRADED, HEALTH_VALVE_FAULT or HEALTH_FAILED
 */
channelHealth_t channelFindHealth(uint32_t faults);

/**
 * @brief Decides whether this channel drives the actuators.
 *
 * Both channels compare the same data, those of the last cycle, so their decisions fit together. If the CCDL fails in one or
 * both directions, both channels use only the wired discretes.
 * @param[in] ownData data that this channel sent in the last cycle @range Not NULL
 * @param[in] health health of this channel in this cycle @range HEALTH_GOOD .. HEALTH_FAILED
 * @param[in] isChannelA this is channel A @range false, true
 * @param[in] inputs inputs of this cycle, the data of the other channel are used @range Not NULL
 * @return true if this channel drives the actuators
 */
bool channelDecide(const channelData_t *ownData, channelHealth_t health, bool isChannelA, const eecInputs_t *inputs);

#endif /* CHANNEL_CONTROL_H */
