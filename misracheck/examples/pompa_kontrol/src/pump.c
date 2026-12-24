/* Kurallara uygun modül: bir kural bilinçli olarak, gerekçesiyle esnetildi. */
#include <stddef.h>
#include "pump.h"

#define PUMP_MBAR_START 2000U
#define PUMP_MBAR_STOP  6000U
#define PUMP_MBAR_LIMIT 9000U

pk_status_t pump_step(pump_state_t *state, uint32_t mbar)
{
    pk_status_t status = PK_OK;

    if (state == NULL)
    {
        return PK_ERR_NULL; /* MISRA-DEV 15.5: geçersiz girdide erken dönüş */
    }

    if (mbar > PUMP_MBAR_LIMIT)
    {
        *state = PUMP_FAULT;
    }
    else
    {
        switch (*state)
        {
            case PUMP_STOPPED:
                if (mbar < PUMP_MBAR_START)
                {
                    *state = PUMP_STARTING;
                }
                break;
            case PUMP_STARTING:
                *state = PUMP_RUNNING;
                break;
            case PUMP_RUNNING:
                if (mbar >= PUMP_MBAR_STOP)
                {
                    *state = PUMP_STOPPED;
                }
                break;
            case PUMP_FAULT:
                /* arıza ancak yeniden başlatmayla kalkar */
                break;
            default:
                status = PK_ERR_RANGE;
                break;
        }
    }
    return status;
}

uint8_t pump_duty(uint32_t mbar)
{
    uint32_t duty = 0U;

    if (mbar < PUMP_MBAR_START)
    {
        duty = 100U;
    }
    else if (mbar < PUMP_MBAR_STOP)
    {
        duty = (100U * (PUMP_MBAR_STOP - mbar)) / (PUMP_MBAR_STOP - PUMP_MBAR_START);
    }
    else
    {
        /* basınç yeterli, pompa dönmez */
    }
    return (uint8_t)duty;
}
