/**
 * @file  channel_control.c
 * @brief Health of this channel and the decision which channel drives the actuators.
 */
#include "channel_control.h"

/** Faults of HEALTH_FAILED: platform, N1 lost, N2 lost */
#define FAILED_FAULTS (0x00400C00U)
/** Fault of HEALTH_VALVE_FAULT: fuel valve */
#define VALVE_FAULT (0x00800000U)
/** Faults of HEALTH_DEGRADED: own sensors. The other channel sends the samples of its sensors, so this channel can still control */
#define DEGRADED_FAULTS (0x00000155U)

channelHealth_t channelFindHealth(uint32_t faults)
{
    channelHealth_t health = HEALTH_GOOD; /* Health of this channel @range HEALTH_GOOD .. HEALTH_FAILED */

    /* LLR-CHANNEL-001 */
    if ((faults & FAILED_FAULTS) != 0U)
    {
        health = HEALTH_FAILED;
    }
    else if ((faults & VALVE_FAULT) != 0U)
    {
        health = HEALTH_VALVE_FAULT;
    }
    else if ((faults & DEGRADED_FAULTS) != 0U)
    {
        health = HEALTH_DEGRADED;
    }
    else
    {
        /* HEALTH_GOOD */
    }
    return health;
}

bool channelDecide(const channelData_t *ownData, channelHealth_t health, bool isChannelA, const eecInputs_t *inputs)
{
    /* LLR-CHANNEL-002 */
    const bool isLinkOk = inputs->isCrossDataValid && inputs->crossData.isReceiving; /* CCDL works in both directions @range false, true */
    const bool isOtherActive = isLinkOk ? inputs->crossData.isInControl /* The other channel drives the actuators @range false, true */
                                        : inputs->isCrossInControl;
    bool       isActive;                                            /* Decision of this cycle @range false, true */

    if (health == HEALTH_FAILED)
    {
        /* LLR-CHANNEL-003 */
        isActive = false;
    }
    else if (isLinkOk && (ownData->health != inputs->crossData.health))
    {
        /* LLR-CHANNEL-004 */
        isActive = (ownData->health < inputs->crossData.health);
    }
    else if (isChannelA)
    {
        /* LLR-CHANNEL-005 */
        isActive = ownData->isInControl || (!isOtherActive);
    }
    else if (isLinkOk)
    {
        /* LLR-CHANNEL-006 */
        isActive = ownData->isInControl && (!isOtherActive);
    }
    else
    {
        /* LLR-CHANNEL-007 */
        isActive = !isOtherActive;
    }
    return isActive;
}
