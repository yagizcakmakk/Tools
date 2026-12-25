/**
 * @file  uart_driver.c
 * @brief UART driver for the MIMXRT1170-EVKB, 8 data bits, no parity, 1 stop bit.
 *
 * Interrupt and application share one receive and one send buffer per channel.
 * Each counter is changed by one side only, therefore the buffers need no lock.
 *
 * The counters have no mirror. The interrupt can change a counter between the
 * reading of the counter and of its mirror, which would look like a bit error. A
 * wrong counter is found by its distance to the other one, and entries that have
 * been used are overwritten, so that a wrong counter cannot repeat an old packet.
 */
#include "uart_driver.h"

#include "fsl_clock.h"
#include "fsl_lpuart.h"

#include <stddef.h>

#if ((UART_RX_BUFFER_SIZE & (UART_RX_BUFFER_SIZE - 1U)) != 0U) || ((UART_TX_BUFFER_SIZE & (UART_TX_BUFFER_SIZE - 1U)) != 0U)
#error "The buffer sizes must be powers of 2, otherwise the positions are wrong when a counter wraps around"
#endif

/* Error flags that the hardware stores together with each received byte */
#define RX_ERROR_FLAGS (LPUART_DATA_NOISY_MASK | LPUART_DATA_PARITYE_MASK | LPUART_DATA_FRETSC_MASK)

/* Hardware of a channel */
typedef struct
{
    LPUART_Type *base;                              /* Registers @range not NULL */
    clock_root_t clock;                             /* Clock from which the baud rate is made */
    IRQn_Type    irq;                               /* Interrupt */
} hardware_t;

/* Buffers of a channel. "Written" and "read" count all entries, the position is the remainder of the size. */
typedef struct
{
    uartFlag_t          isReady;                       /* UART_TRUE after uartInit() succeeded */
    volatile uint32_t   rxWritten;                     /* Changed by the interrupt */
    volatile uint32_t   rxRead;                        /* Changed by the application */
    volatile uint32_t   txWritten;                     /* Changed by the application */
    volatile uint32_t   txRead;                        /* Changed by the interrupt */
    volatile uint16_t   rxEvents[UART_RX_BUFFER_SIZE]; /* Received bytes and errors */
    volatile uint8_t    txBytes[UART_TX_BUFFER_SIZE];  /* Bytes to send */
} channel_t;

static uartFlag_t isChannelReady(uint8_t channel);
static void handleInterrupt(uint8_t channel);
static void addEvent(channel_t *buffers, uint16_t event);
static void sendNextByte(channel_t *buffers, LPUART_Type *base);

/* Entries of the interrupt vector table in startup_mimxrt1176_cm7.c */
void LPUART1_IRQHandler(void);
void LPUART7_IRQHandler(void);

static const hardware_t hardwareTable[UART_CHANNEL_COUNT] =
{
    [UART_CHANNEL_0] = {LPUART1, kCLOCK_Root_Lpuart1, LPUART1_IRQn},
    [UART_CHANNEL_1] = {LPUART7, kCLOCK_Root_Lpuart7, LPUART7_IRQn}
};

static channel_t channels[UART_CHANNEL_COUNT]; /* Buffers of all channels */

uartFlag_t uartInit(uint8_t channel, uint32_t baudRate)
{
    uartFlag_t isReady = UART_FALSE; /* Return value */

    /* UD-01, UD-02 */
    if (channel < UART_CHANNEL_COUNT)
    {
        const hardware_t *hardware = &hardwareTable[channel]; /* Hardware of the channel @range not NULL */
        channel_t        *buffers  = &channels[channel];      /* Buffers of the channel @range not NULL */
        lpuart_config_t   settings;                            /* Settings for the driver of the SDK */

        (void)DisableIRQ(hardware->irq);
        buffers->rxWritten = 0U;
        buffers->rxRead    = 0U;
        buffers->txWritten = 0U;
        buffers->txRead    = 0U;

        if (baudRate > 0U)
        {
            LPUART_GetDefaultConfig(&settings); /* 8 data bits, no parity, 1 stop bit */
            settings.baudRate_Bps = baudRate;
            settings.enableTx     = true;
            settings.enableRx     = true;

            if (LPUART_Init(hardware->base, &settings, CLOCK_GetRootClockFreq(hardware->clock)) == kStatus_Success)
            {
                LPUART_EnableInterrupts(hardware->base, (uint32_t)kLPUART_RxDataRegFullInterruptEnable |
                                                            (uint32_t)kLPUART_RxOverrunInterruptEnable);
                isReady = UART_TRUE;
            }
        }

        buffers->isReady = isReady;

        if (isReady == UART_TRUE)
        {
            (void)EnableIRQ(hardware->irq);
        }
    }

    return isReady;
}

uartFlag_t uartWrite(uint8_t channel, const uint8_t *data, uint32_t length)
{
    uartFlag_t isTaken = UART_FALSE; /* Return value */

    /* UD-03, UD-04, UD-05 */
    if ((isChannelReady(channel) == UART_TRUE) && (data != NULL))
    {
        channel_t *buffers = &channels[channel];        /* Buffers of the channel @range not NULL */
        uint32_t   written = buffers->txWritten;        /* Counter of the first new byte */
        uint32_t   used    = written - buffers->txRead; /* Bytes in the buffer @range 0 .. UART_TX_BUFFER_SIZE */
        uint32_t   i;                                   /* Index of the byte */

        if (used > UART_TX_BUFFER_SIZE)
        {
            /* UD-12: bit error in a counter. The bytes in the buffer are dropped. */
            written = buffers->txRead;
            used    = 0U;
        }

        if (length <= (UART_TX_BUFFER_SIZE - used))
        {
            for (i = 0U; i < length; i++)
            {
                buffers->txBytes[(written + i) % UART_TX_BUFFER_SIZE] = data[i];
            }

            buffers->txWritten = written + length;
            LPUART_EnableInterrupts(hardwareTable[channel].base, (uint32_t)kLPUART_TxDataRegEmptyInterruptEnable);
            isTaken = UART_TRUE;
        }
    }

    return isTaken;
}

uint32_t uartRead(uint8_t channel, uint16_t *events, uint32_t size)
{
    uint32_t count = 1U; /* Return value */
    uint32_t i;          /* Index of the event */

    events[0] = UART_EVENT_ERROR;

    /* UD-03, UD-06, UD-10 */
    if (isChannelReady(channel) == UART_TRUE)
    {
        channel_t     *buffers = &channels[channel]; /* Buffers of the channel @range not NULL */
        const uint32_t written = buffers->rxWritten; /* Counter behind the newest event */
        const uint32_t read    = buffers->rxRead;    /* Counter of the oldest event */
        const uint32_t waiting = written - read;     /* Events in the buffer @range 0 .. UART_RX_BUFFER_SIZE */

        if (waiting > UART_RX_BUFFER_SIZE)
        {
            /* UD-12: bit error in a counter. The events in the buffer are dropped, one error is returned. */
            buffers->rxRead = written;
        }
        else
        {
            count = (waiting < size) ? waiting : size;

            for (i = 0U; i < count; i++)
            {
                events[i] = buffers->rxEvents[(read + i) % UART_RX_BUFFER_SIZE];
                buffers->rxEvents[(read + i) % UART_RX_BUFFER_SIZE] = UART_EVENT_ERROR; /* UD-15 */
            }

            buffers->rxRead = read + count;
        }
    }

    return count;
}

/**
 * @brief Interrupt of LPUART1 (UD-11).
 */
void LPUART1_IRQHandler(void)
{
    handleInterrupt(UART_CHANNEL_0);
    SDK_ISR_EXIT_BARRIER;
}

/**
 * @brief Interrupt of LPUART7 (UD-11).
 */
void LPUART7_IRQHandler(void)
{
    handleInterrupt(UART_CHANNEL_1);
    SDK_ISR_EXIT_BARRIER;
}

/**
 * @brief Checks whether a channel can be used (UD-03).
 * @param[in] channel  Channel number
 * @return UART_TRUE if the channel exists and uartInit() succeeded for it, otherwise UART_FALSE
 */
static uartFlag_t isChannelReady(uint8_t channel)
{
    return ((channel < UART_CHANNEL_COUNT) && (channels[channel].isReady == UART_TRUE)) ? UART_TRUE : UART_FALSE;
}

/**
 * @brief Takes at most one received byte and sends at most one byte (UD-06 .. UD-08, UD-11).
 *
 * The hardware calls the interrupt again as long as there is something to do.
 * After an overrun it stores no new bytes until the flag is cleared. The flag is
 * only handled when all bytes from before the loss have been taken, this keeps
 * the order.
 *
 * @param[in] channel  Channel number @range 0 .. UART_CHANNEL_COUNT - 1
 */
static void handleInterrupt(uint8_t channel)
{
    LPUART_Type   *base    = hardwareTable[channel].base; /* Registers @range not NULL */
    channel_t     *buffers = &channels[channel];          /* Buffers of the channel @range not NULL */
    const uint32_t flags   = LPUART_GetStatusFlags(base); /* State of the UART */
    uint32_t       data;                                  /* Received byte with its error flags */

    if ((flags & (uint32_t)kLPUART_RxDataRegFullFlag) != 0U)
    {
        data = base->DATA;

        if ((data & RX_ERROR_FLAGS) != 0U)
        {
            addEvent(buffers, UART_EVENT_ERROR);
        }
        else
        {
            addEvent(buffers, (uint16_t)(data & UART_EVENT_BYTE_MAX));
        }
    }
    else if ((flags & (uint32_t)kLPUART_RxOverrunFlag) != 0U)
    {
        (void)LPUART_ClearStatusFlags(base, (uint32_t)kLPUART_RxOverrunFlag);
        addEvent(buffers, UART_EVENT_ERROR);
    }
    else
    {
        /* Nothing was received */
    }

    if ((flags & (uint32_t)kLPUART_TxDataRegEmptyFlag) != 0U)
    {
        sendNextByte(buffers, base);
    }
}

/**
 * @brief Appends an event to the receive buffer (UD-09).
 *
 * The last free place always takes an error, so the loss of events is never
 * hidden. If the buffer is full, the event is dropped. This is also done if a
 * counter has a bit error, uartRead() corrects it.
 *
 * @param[in,out] buffers  Buffers of the channel @range not NULL
 * @param[in]     event    Received byte or UART_EVENT_ERROR @range 0 .. UART_EVENT_ERROR
 */
static void addEvent(channel_t *buffers, uint16_t event)
{
    const uint32_t written = buffers->rxWritten;        /* Counter of the new event */
    const uint32_t used    = written - buffers->rxRead; /* Events in the buffer @range 0 .. UART_RX_BUFFER_SIZE */

    if (used < UART_RX_BUFFER_SIZE)
    {
        buffers->rxEvents[written % UART_RX_BUFFER_SIZE] = (used < (UART_RX_BUFFER_SIZE - 1U)) ? event : UART_EVENT_ERROR;
        buffers->rxWritten                               = written + 1U;
    }
}

/**
 * @brief Passes the next byte to the UART, or switches the send interrupt off if there is none (UD-04, UD-12, UD-15).
 * @param[in,out] buffers  Buffers of the channel @range not NULL
 * @param[in]     base     Registers @range not NULL
 */
static void sendNextByte(channel_t *buffers, LPUART_Type *base)
{
    const uint32_t read    = buffers->txRead;           /* Counter of the next byte */
    const uint32_t waiting = buffers->txWritten - read; /* Bytes in the buffer @range 0 .. UART_TX_BUFFER_SIZE */

    if ((waiting > 0U) && (waiting <= UART_TX_BUFFER_SIZE))
    {
        LPUART_WriteByte(base, buffers->txBytes[read % UART_TX_BUFFER_SIZE]);
        buffers->txBytes[read % UART_TX_BUFFER_SIZE] = 0U;
        buffers->txRead                              = read + 1U;
    }
    else
    {
        LPUART_DisableInterrupts(base, (uint32_t)kLPUART_TxDataRegEmptyInterruptEnable);
    }
}
