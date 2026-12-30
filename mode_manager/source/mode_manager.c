/**
 * @file  mode_manager.c
 * @brief Decides whether the ECU works in Operational or in Maintenance mode.
 */
#include "mode_manager.h"

#include <stdint.h>

/** Current mode of the ECU */
static ecuMode_t currentMode;

/** modeManagerUpdate() calls since modeManagerInit(), stops at the end of the window @range 0 .. MAINTENANCE_WINDOW_CALLS */
static uint16_t callCount;

void modeManagerInit(void)
{
    /* LLR-MODE_TXT-001, LLR-MODE_TXT-002, LLR-MODE_PSC-001 */
    currentMode = MODE_OPERATIONAL;
    callCount = 0U;
}

void modeManagerUpdate(bool isMaintenanceMessageReceived, bool isOnGround)
{
    /* LLR-MODE_TXT-003 .. LLR-MODE_TXT-007, LLR-MODE_PSC-002 */
    if (callCount < MAINTENANCE_WINDOW_CALLS)
    {
        callCount++;

        if (isMaintenanceMessageReceived && isOnGround)
        {
            currentMode = MODE_MAINTENANCE;
        }
    }
}

ecuMode_t modeManagerGetMode(void)
{
    /* LLR-MODE_TXT-008, LLR-MODE_PSC-003 */
    return currentMode;
}
