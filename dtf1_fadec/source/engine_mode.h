/**
 * @file  engine_mode.h
 * @brief Engine mode: start sequence, run, protective shutdown and the commands of starter, ignition and shut-off valve.
 */
#ifndef ENGINE_MODE_H
#define ENGINE_MODE_H

#include "eec_types.h"

/** Memory of the engine mode */
typedef struct
{
    engineMode_t  mode;        /**< Current mode @range MODE_OFF .. MODE_ABORT */
    abortReason_t abortReason; /**< Reason of the last abort, cleared by the next start @range ABORT_NONE .. ABORT_BAD_MODE */
    uint32_t      cycles;      /**< Cycles in the current start phase @range 0 .. 6000 */
    float32_t     ittAtLight;  /**< ITT when the fuel was opened, degC @range -60.0 .. 1200.0 */
} modeState_t;

/** Conditions for the mode transitions of one cycle, in addition to the signals */
typedef struct
{
    bool isMasterOn;         /**< Engine master switch @range false, true */
    bool isInControl;        /**< This channel drives the actuators @range false, true */
    bool isChannelFailed;    /**< This channel is not able to control the engine @range false, true */
    bool isOverspeedTripped; /**< Trip command of the overspeed protection @range false, true */
    bool isTestPassed;       /**< The overspeed protection test was passed @range false, true */
} modeInputs_t;

/** On/off commands that belong to a mode */
typedef struct
{
    bool isFuelValveOpen; /**< Shut-off valve @range false, true */
    bool isIgnitionOn;    /**< Ignition exciter @range false, true */
    bool isStarterOn;     /**< Starter @range false, true */
} modeCommands_t;

/**
 * @brief Sets MODE_OFF.
 * @param[out] state memory of the engine mode @range Not NULL
 */
void modeInit(modeState_t *state);

/**
 * @brief Does the mode transitions of one cycle.
 * @param[in,out] state memory of the engine mode @range Not NULL
 * @param[in] signals selected signals @range SIGNAL_COUNT elements
 * @param[in] inputs other conditions @range Not NULL
 */
void modeUpdate(modeState_t *state, const sample_t signals[SIGNAL_COUNT], const modeInputs_t *inputs);

/**
 * @brief Follows the channel in control.
 * @param[in,out] state memory of the engine mode @range Not NULL
 * @param[in] crossData data of the channel in control, mode and abort reason are taken over @range Not NULL
 * @param[in] itt selected ITT, degC @range -60.0 .. 1200.0
 */
void modeTrack(modeState_t *state, const channelData_t *crossData, float32_t itt);

/**
 * @brief Returns the on/off commands of the current mode.
 * @param[in] state memory of the engine mode @range Not NULL
 * @param[in] n2 selected core speed, % @range 0.0 .. 130.0
 * @return commands of shut-off valve, ignition and starter
 */
modeCommands_t modeGetCommands(const modeState_t *state, float32_t n2);

#endif /* ENGINE_MODE_H */
