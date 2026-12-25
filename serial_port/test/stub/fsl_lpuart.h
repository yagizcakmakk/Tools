/**
 * @file  fsl_lpuart.h
 * @brief The part of NXP's SDK that uart_driver.c uses, for the tests on a PC.
 *
 * Names and numbers are those of the SDK, the functions are in test_uart_driver.c.
 */
#ifndef FSL_LPUART_H
#define FSL_LPUART_H

#include "fsl_clock.h"

#include <stdbool.h>
#include <stdint.h>

typedef struct
{
    volatile uint32_t DATA;
} LPUART_Type;

typedef struct
{
    uint32_t baudRate_Bps;
    bool     enableTx;
    bool     enableRx;
    bool     isDefault;     /* Stands for all other settings: LPUART_GetDefaultConfig() was called */
} lpuart_config_t;

extern LPUART_Type g_lpuart[2];

#define LPUART1 (&g_lpuart[0])
#define LPUART7 (&g_lpuart[1])

#define LPUART_DATA_FRETSC_MASK  (0x2000U)
#define LPUART_DATA_PARITYE_MASK (0x4000U)
#define LPUART_DATA_NOISY_MASK   (0x8000U)

enum
{
    kLPUART_TxDataRegEmptyInterruptEnable = 0x800000,
    kLPUART_RxDataRegFullInterruptEnable  = 0x200000,
    kLPUART_RxOverrunInterruptEnable      = 0x8000000
};

enum
{
    kLPUART_TxDataRegEmptyFlag = 0x800000,
    kLPUART_RxDataRegFullFlag  = 0x200000,
    kLPUART_RxOverrunFlag      = 0x80000
};

void     LPUART_GetDefaultConfig(lpuart_config_t *config);
status_t LPUART_Init(LPUART_Type *base, const lpuart_config_t *config, uint32_t srcClock_Hz);
void     LPUART_EnableInterrupts(LPUART_Type *base, uint32_t mask);
void     LPUART_DisableInterrupts(LPUART_Type *base, uint32_t mask);
uint32_t LPUART_GetEnabledInterrupts(LPUART_Type *base);
uint32_t LPUART_GetStatusFlags(LPUART_Type *base);
status_t LPUART_ClearStatusFlags(LPUART_Type *base, uint32_t mask);
void     LPUART_WriteByte(LPUART_Type *base, uint8_t data);

#endif /* FSL_LPUART_H */
