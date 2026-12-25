/**
 * @file  fsl_clock.h
 * @brief The part of NXP's SDK that uart_driver.c uses, for the tests on a PC.
 *
 * Names and numbers are those of the SDK, the functions are in test_uart_driver.c.
 */
#ifndef FSL_CLOCK_H
#define FSL_CLOCK_H

#include <stdint.h>

typedef int32_t status_t;

enum
{
    kStatus_Success = 0,
    kStatus_Fail    = 1
};

typedef enum
{
    kCLOCK_Root_Lpuart1 = 25,
    kCLOCK_Root_Lpuart7 = 31
} clock_root_t;

typedef enum
{
    LPUART1_IRQn = 20,
    LPUART7_IRQn = 26
} IRQn_Type;

#define SDK_ISR_EXIT_BARRIER ((void)0)

uint32_t CLOCK_GetRootClockFreq(clock_root_t root);
status_t EnableIRQ(IRQn_Type interrupt);
status_t DisableIRQ(IRQn_Type interrupt);

#endif /* FSL_CLOCK_H */
