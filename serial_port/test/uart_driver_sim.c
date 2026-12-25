/**
 * @file  uart_driver_sim.c
 * @brief Simulated UART driver for the tests on a PC.
 */
#include "uart_driver_sim.h"

#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#define CHANNELS  2U
#define LINE_SIZE 200000U
#define ERROR     0x100U    /* Marks an error on the line, bytes are 0x00 .. 0xFF */

typedef struct
{
    uint16_t     line[LINE_SIZE];
    size_t       written;
    size_t       read;
    unsigned int pollCount;
    uint8_t      sent[LINE_SIZE];
    size_t       sentLength;
    unsigned int writeCount;
} Channel_t;

static Channel_t   s_channel[CHANNELS];
static Uart_Flag_t s_writeResult = UART_TRUE;
static void      (*s_pollHook)(void);

void UartSim_Reset(void)
{
    size_t i;

    for (i = 0U; i < CHANNELS; i++)
    {
        s_channel[i].written    = 0U;
        s_channel[i].read       = 0U;
        s_channel[i].pollCount  = 0U;
        s_channel[i].sentLength = 0U;
        s_channel[i].writeCount = 0U;
    }
    s_writeResult = UART_TRUE;
    s_pollHook = NULL;
}

static void Append(uint8_t channel, uint16_t event)
{
    if (s_channel[channel].written >= LINE_SIZE)
    {
        abort();
    }
    s_channel[channel].line[s_channel[channel].written] = event;
    s_channel[channel].written++;
}

void UartSim_Arrive(uint8_t channel, const uint8_t *data, size_t length)
{
    size_t i;

    for (i = 0U; i < length; i++)
    {
        Append(channel, data[i]);
    }
}

void UartSim_ArriveError(uint8_t channel)
{
    Append(channel, ERROR);
}

size_t UartSim_Waiting(uint8_t channel)
{
    return s_channel[channel].written - s_channel[channel].read;
}

unsigned int UartSim_PollCount(uint8_t channel)
{
    return s_channel[channel].pollCount;
}

void UartSim_SetPollHook(void (*hook)(void))
{
    s_pollHook = hook;
}

void UartSim_SetWriteResult(Uart_Flag_t result)
{
    s_writeResult = result;
}

const uint8_t *UartSim_LastWrite(uint8_t channel, size_t *length)
{
    *length = s_channel[channel].sentLength;
    return s_channel[channel].sent;
}

unsigned int UartSim_WriteCount(uint8_t channel)
{
    return s_channel[channel].writeCount;
}

Uart_Flag_t Uart_Write(uint8_t channel, const uint8_t *data, uint32_t length)
{
    s_channel[channel].writeCount++;
    if (s_writeResult == UART_TRUE)
    {
        memcpy(s_channel[channel].sent, data, length);
        s_channel[channel].sentLength = length;
    }
    return s_writeResult;
}

Uart_Flag_t Uart_ReadAndClearError(uint8_t channel)
{
    bool isError = (UartSim_Waiting(channel) > 0U) && (s_channel[channel].line[s_channel[channel].read] == ERROR);

    s_channel[channel].pollCount++;
    if (s_pollHook != NULL)
    {
        s_pollHook();
    }
    if (isError)
    {
        s_channel[channel].read++;
    }
    return isError ? UART_TRUE : UART_FALSE;
}

Uart_Flag_t Uart_IsByteWaiting(uint8_t channel)
{
    return (UartSim_Waiting(channel) > 0U) ? UART_TRUE : UART_FALSE;
}

uint8_t Uart_ReadByte(uint8_t channel)
{
    uint8_t data;

    if (UartSim_Waiting(channel) == 0U)
    {
        abort();    /* The driver must only be asked for a byte that is waiting */
    }
    data = (uint8_t)s_channel[channel].line[s_channel[channel].read];
    s_channel[channel].read++;
    return data;
}
