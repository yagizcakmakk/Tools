/**
 * @file  eec_app.c
 * @brief Entry points of the DTF-1 EEC application software.
 */
#include "eec_app.h"

#include "channel_control.h"

/**
 * @brief Returns one bit of the fault word.
 * @param[in] bit number of the bit @range 0 .. 23
 * @param[in] isFaulty the fault is present @range false, true
 * @return 0 if the fault is not present, otherwise a word in which only this bit is set
 */
static uint32_t faultBit(uint32_t bit, bool isFaulty)
{
    /* LLR-APP-004 */
    return isFaulty ? ((uint32_t)1U << bit) : 0U;
}

/**
 * @brief Collects the faults of this cycle.
 * @param[in,out] app memory of the application software @range Not NULL
 * @param[in] inputs inputs of this cycle @range Not NULL
 * @param[in] signals selected signals @range SIGNAL_COUNT elements
 * @return fault word, see FAULT_BIT_x
 */
static uint32_t collectFaults(eecApp_t *app, const eecInputs_t *inputs, const sample_t signals[SIGNAL_COUNT])
{
    const bool isTestMissing = (app->mode.mode > MODE_TEST) /* The protection was not tested @range false, true */
                               && (!app->overspeed.isTestPassed);
    uint32_t   faults; /* Fault word @range 0 .. 0x00FFFFFF */

    /* LLR-APP-003 */
    if (app->mode.mode == MODE_OFF)
    {
        app->isFuelValveFaulty = false;
    }
    if (!inputs->isFuelValveOk)
    {
        app->isFuelValveFaulty = true;
    }

    /* LLR-APP-004 */
    faults = faultBit(FAULT_BIT_OVERSPEED_TEST, isTestMissing) | faultBit(FAULT_BIT_CROSS_DATA, !inputs->isCrossDataValid)
             | faultBit(FAULT_BIT_PLATFORM, !inputs->isPlatformOk) | faultBit(FAULT_BIT_FUEL_VALVE, app->isFuelValveFaulty);
    for (uint32_t i = 0U; i < SIGNAL_COUNT; i++)
    {
        for (uint32_t j = 0U; j < SENSOR_COUNT; j++)
        {
            faults |= faultBit(FAULT_BIT_SENSOR + (SENSOR_COUNT * i) + j, app->signals[i].sensors[j].fault.isConfirmed);
        }
        faults |= faultBit(FAULT_BIT_LOST + i, !signals[i].isValid);
        faults |= faultBit(FAULT_BIT_DISAGREEMENT + i, app->signals[i].disagreement.isConfirmed);
    }
    return faults;
}

void eecAppInit(eecApp_t *app, bool isChannelA)
{
    /* LLR-APP-001 */
    signalInit(app->signals);
    overspeedInit(&app->overspeed);
    modeInit(&app->mode);
    fuelInit(&app->fuel);
    app->ownData.health      = HEALTH_FAILED;
    app->ownData.mode        = MODE_OFF;
    app->ownData.fuelFlow    = 0.0F;
    app->ownData.isInControl = false;
    app->ownData.isReceiving = false;
    app->ownData.abortReason = ABORT_NONE;
    app->isChannelA          = isChannelA;
    app->isFuelValveFaulty   = false;
}

void eecAppStep(eecApp_t *app, const eecInputs_t *inputs, eecOutputs_t *outputs)
{
    sample_t        signals[SIGNAL_COUNT];             /* Selected signals @range See sample_t */
    modeCommands_t  commands = {false, false, false};  /* On/off commands @range See modeCommands_t */
    float32_t       fuelFlow = 0.0F;                   /* Fuel metering valve command, kg/h @range 0.0 .. 600.0 */
    channelHealth_t health;                            /* Health of this channel @range HEALTH_GOOD .. HEALTH_FAILED */
    bool            isInControl;                       /* This channel drives the actuators @range false, true */
    bool            isFollowing;                       /* The other channel is in control and its data are valid @range false, true */
    bool            isTripped;                         /* Trip of the overspeed protection @range false, true */

    /* LLR-APP-002 */
    signalUpdate(app->signals, inputs->sensors, app->mode.mode == MODE_OFF, signals);
    isTripped       = overspeedUpdate(&app->overspeed, inputs->sensors, app->mode.mode, inputs->isOverspeedCoilOn);
    outputs->faults = collectFaults(app, inputs, signals);
    health          = channelFindHealth(outputs->faults);
    isInControl     = channelDecide(&app->ownData, health, app->isChannelA, inputs);

    isFollowing     = (!isInControl) && inputs->isCrossDataValid && inputs->crossData.isInControl;

    if (isFollowing && (health != HEALTH_FAILED))
    {
        /* LLR-APP-006 */
        modeTrack(&app->mode, &inputs->crossData, signals[SIGNAL_ITT].value);
    }
    else
    {
        /* LLR-APP-005 */
        const modeInputs_t modeInputs = {inputs->isMasterOn, /* Conditions of the mode transitions @range See modeInputs_t */
                                         isInControl, health == HEALTH_FAILED, isTripped, app->overspeed.isTestPassed};

        modeUpdate(&app->mode, signals, &modeInputs);
    }

    /* LLR-APP-009: without control all commands stay off */
    if (isInControl)
    {
        /* LLR-APP-007 */
        fuelUpdate(&app->fuel, signals, app->mode.mode);
        commands = modeGetCommands(&app->mode, signals[SIGNAL_N2].value);
        fuelFlow = app->fuel.fuelFlow;
    }
    else
    {
        /* LLR-APP-008 */
        fuelTrack(&app->fuel, signals, isFollowing ? inputs->crossData.fuelFlow : app->fuel.fuelFlow);
    }
    outputs->isFuelValveOpen = commands.isFuelValveOpen;
    outputs->isIgnitionOn    = commands.isIgnitionOn;
    outputs->isStarterOn     = commands.isStarterOn;
    outputs->fuelFlow        = fuelFlow;

    /* LLR-APP-010 */
    outputs->isOverspeedCoilOn = isTripped;

    /* LLR-APP-011 */
    app->ownData.health      = health;
    app->ownData.mode        = app->mode.mode;
    app->ownData.fuelFlow    = app->fuel.fuelFlow;
    app->ownData.isInControl = isInControl;
    app->ownData.isReceiving = inputs->isCrossDataValid;
    app->ownData.abortReason = app->mode.abortReason;
    outputs->ownData         = app->ownData;
}
