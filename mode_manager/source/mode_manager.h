/**
 * @file  mode_manager.h
 * @brief Decides whether the ECU works in Operational or in Maintenance mode.
 *
 * modeManagerInit() is called once at power-up, then modeManagerUpdate() every
 * 10 ms. LLR-MODE_TXT-xxx and LLR-MODE_PSC-xxx in the comments are the textual
 * and the pseudocode low-level requirements.
 */
#ifndef MODE_MANAGER_H
#define MODE_MANAGER_H

#include <stdbool.h>

/** modeManagerUpdate() calls in which the Maintenance message is accepted: 5 s at one call per 10 ms */
#define MAINTENANCE_WINDOW_CALLS (500U)

/** Mode of the ECU */
typedef enum
{
    MODE_OPERATIONAL = 0, /**< Normal operation, also the mode after power-up */
    MODE_MAINTENANCE = 1  /**< Maintenance on the ground */
} ecuMode_t;

/**
 * @brief Sets the mode to Operational and opens the acceptance window for the Maintenance message.
 */
void modeManagerInit(void);

/**
 * @brief Switches to Maintenance mode if the message arrives in time and the ECU is on the ground.
 * @param[in] isMaintenanceMessageReceived true if a valid Maintenance message was received since the last call @range false, true
 * @param[in] isOnGround true if the on-ground discrete (weight on wheels) is ON @range false, true
 */
void modeManagerUpdate(bool isMaintenanceMessageReceived, bool isOnGround);

/**
 * @brief Returns the current mode.
 * @return MODE_OPERATIONAL or MODE_MAINTENANCE
 */
ecuMode_t modeManagerGetMode(void);

#endif /* MODE_MANAGER_H */
