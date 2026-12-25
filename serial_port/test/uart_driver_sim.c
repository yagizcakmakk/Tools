/**
 * @file  uart_driver_sim.c
 * @brief Simulated UART driver for the tests on a PC.
 */
#include "uart_driver_sim.h"

#include <stdlib.h>
#include <string.h>

#define CHANNELS  2U
#define LINE_SIZE 200000U

typedef struct
{
    uint16_t     line[LINE_SIZE];
    size_t       written;
    size_t       read;
    uint8_t      sent[LINE_SIZE];
    size_t       sentLength;
    unsigned int writeCount;
} simChannel_t;

static simChannel_t simChannels[CHANNELS];
static uartFlag_t   writeResult = UART_TRUE;
static void       (*readHook)(void);

void uartSimReset(void)
{
    size_t i;

    for (i = 0U; i < CHANNELS; i++)
    {
        simChannels[i].written    = 0U;
        simChannels[i].read       = 0U;
        simChannels[i].sentLength = 0U;
        simChannels[i].writeCount = 0U;
    }
    writeResult = UART_TRUE;
    readHook = NULL;
}

static void append(uint8_t channel, uint16_t event)
{
    if (simChannels[channel].written >= LINE_SIZE)
    {
        abort();
    }
    simChannels[channel].line[simChannels[channel].written] = event;
    simChannels[channel].written++;
}

void uartSimArrive(uint8_t channel, const uint8_t *data, size_t length)
{
    size_t i;

    for (i = 0U; i < length; i++)
    {
        append(channel, data[i]);
    }
}

void uartSimArriveError(uint8_t channel)
{
    append(channel, UART_EVENT_ERROR);
}

size_t uartSimWaiting(uint8_t channel)
{
    return simChannels[channel].written - simChannels[channel].read;
}

void uartSimSetReadHook(void (*hook)(void))
{
    readHook = hook;
}

void uartSimSetWriteResult(uartFlag_t result)
{
    writeResult = result;
}

const uint8_t *uartSimLastWrite(uint8_t channel, size_t *length)
{
    *length = simChannels[channel].sentLength;
    return simChannels[channel].sent;
}

unsigned int uartSimWriteCount(uint8_t channel)
{
    return simChannels[channel].writeCount;
}

uartFlag_t uartWrite(uint8_t channel, const uint8_t *data, uint32_t length)
{
    simChannels[channel].writeCount++;
    if (writeResult == UART_TRUE)
    {
        memcpy(simChannels[channel].sent, data, length);
        simChannels[channel].sentLength = length;
    }
    return writeResult;
}

uint32_t uartRead(uint8_t channel, uint16_t *events, uint32_t size)
{
    uint32_t count = 0U;

    if (readHook != NULL)
    {
        readHook();
    }
    while ((count < size) && (uartSimWaiting(channel) > 0U))
    {
        events[count] = simChannels[channel].line[simChannels[channel].read];
        simChannels[channel].read++;
        count++;
    }
    return count;
}
