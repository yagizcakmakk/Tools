/**
 * @file  uart_driver.c
 * @brief UART driver for the MIMXRT1170-EVKB, 8 data bits, no parity, 1 stop bit.
 *
 * Interrupt and application share one receive and one send buffer per channel.
 * Each counter is changed by one side only, therefore the buffers need no lock.
 *
 * A wrong counter would lose bytes or repeat old ones. Therefore each counter has
 * three copies, a single bit error in one of them has no effect.
 */
#include "uart_driver.h"

#include "fsl_clock.h"
#include "fsl_lpuart.h"

#include <stddef.h>

#if ((UART_RX_BUFFER_SIZE & (UART_RX_BUFFER_SIZE - 1U)) != 0U) || ((UART_TX_BUFFER_SIZE & (UART_TX_BUFFER_SIZE - 1U)) != 0U)
#error "The buffer sizes must be powers of 2, otherwise the positions are wrong when a counter wraps around"
#endif

/* Received events. One wrong bit never turns EVENT_ERROR into a byte (UD-14). */
#define EVENT_BYTE_MAX (0x00FFU) /* Events up to this value are received bytes */
#define EVENT_ERROR    (0x5500U) /* Bytes were lost or damaged here */
#define EVENT_NONE     (0xAA00U) /* Nothing is waiting */

/* Error flags that the hardware stores together with each received byte */
#define RX_ERROR_FLAGS (LPUART_DATA_NOISY_MASK | LPUART_DATA_PARITYE_MASK | LPUART_DATA_FRETSC_MASK)

/* Hardware of a channel */
typedef struct
{
    LPUART_Type *base;                              /* Registers @range not NULL */
    clock_root_t clock;                             /* Clock from which the baud rate is made */
    IRQn_Type    irq;                               /* Interrupt */
} Hardware_t;

/* Counter in three copies. The side that changes it writes them in this order, both sides read them in this order. */
typedef struct
{
    volatile uint32_t copy1; /* First copy */
    volatile uint32_t copy2; /* Second copy */
    volatile uint32_t copy3; /* Third copy */
} Counter_t;

/* Buffers of a channel. "Written" and "read" count all entries, the position is the remainder of the size. */
typedef struct
{
    volatile Uart_Flag_t isReady;                       /* UART_TRUE after Uart_Init() succeeded */
    volatile Uart_Flag_t isReadyMirror;                 /* Second copy of isReady */
    Counter_t            rxWritten;                     /* Changed by the interrupt */
    Counter_t            rxRead;                        /* Changed by the application */
    Counter_t            txWritten;                     /* Changed by the application */
    Counter_t            txRead;                        /* Changed by the interrupt */
    volatile uint16_t    rxEvents[UART_RX_BUFFER_SIZE]; /* Received bytes and errors */
    volatile uint8_t     txBytes[UART_TX_BUFFER_SIZE];  /* Bytes to send */
} Channel_t;

static Uart_Flag_t IsChannelReady(uint8_t channel);
static uint32_t    GetCounter(const Counter_t *counter);
static void        SetCounter(Counter_t *counter, uint32_t value);
static uint16_t    GetOldestEvent(const Channel_t *buffers);
static void        RemoveOldestEvent(Channel_t *buffers);
static void        HandleInterrupt(uint8_t channel);
static void        AddEvent(Channel_t *buffers, uint16_t event);
static void        SendNextByte(Channel_t *buffers, LPUART_Type *base);

/* Entries of the interrupt vector table in startup_mimxrt1176_cm7.c */
void LPUART1_IRQHandler(void);
void LPUART7_IRQHandler(void);

static const Hardware_t s_hardware[UART_CHANNEL_COUNT] =
{
    [UART_CHANNEL_0] = {LPUART1, kCLOCK_Root_Lpuart1, LPUART1_IRQn},
    [UART_CHANNEL_1] = {LPUART7, kCLOCK_Root_Lpuart7, LPUART7_IRQn}
};

static Channel_t s_channel[UART_CHANNEL_COUNT]; /* Buffers of all channels */

Uart_Flag_t Uart_Init(uint8_t channel, uint32_t baudRate)
{
    Uart_Flag_t isReady = UART_FALSE; /* Return value */

    /* UD-01, UD-02 */
    if (channel < UART_CHANNEL_COUNT)
    {
        const Hardware_t *hardware = &s_hardware[channel]; /* Hardware of the channel @range not NULL */
        Channel_t        *buffers  = &s_channel[channel];  /* Buffers of the channel @range not NULL */
        lpuart_config_t   settings;                        /* Settings for the driver of the SDK */

        (void)DisableIRQ(hardware->irq);
        SetCounter(&buffers->rxWritten, 0U);
        SetCounter(&buffers->rxRead, 0U);
        SetCounter(&buffers->txWritten, 0U);
        SetCounter(&buffers->txRead, 0U);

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

        buffers->isReady       = isReady;
        buffers->isReadyMirror = isReady;

        if (isReady == UART_TRUE)
        {
            (void)EnableIRQ(hardware->irq);
        }
    }

    return isReady;
}

Uart_Flag_t Uart_Write(uint8_t channel, const uint8_t *data, uint32_t length)
{
    Uart_Flag_t isTaken = UART_FALSE; /* Return value */

    /* UD-03, UD-04, UD-05 */
    if ((IsChannelReady(channel) == UART_TRUE) && (data != NULL))
    {
        Channel_t     *buffers = &s_channel[channel];                    /* Buffers of the channel @range not NULL */
        const uint32_t written = GetCounter(&buffers->txWritten);        /* Counter of the first new byte */
        const uint32_t used    = written - GetCounter(&buffers->txRead); /* Bytes in the buffer @range 0 .. UART_TX_BUFFER_SIZE */
        uint32_t       i;                                                /* Index of the byte */

        if (length <= (UART_TX_BUFFER_SIZE - used))
        {
            for (i = 0U; i < length; i++)
            {
                buffers->txBytes[(written + i) % UART_TX_BUFFER_SIZE] = data[i];
            }

            SetCounter(&buffers->txWritten, written + length);
            LPUART_EnableInterrupts(s_hardware[channel].base, (uint32_t)kLPUART_TxDataRegEmptyInterruptEnable);
            isTaken = UART_TRUE;
        }
    }

    return isTaken;
}

Uart_Flag_t Uart_ReadAndClearError(uint8_t channel)
{
    Uart_Flag_t isError = UART_TRUE; /* Return value */

    /* UD-03, UD-10 */
    if (IsChannelReady(channel) == UART_TRUE)
    {
        if (GetOldestEvent(&s_channel[channel]) == EVENT_ERROR)
        {
            RemoveOldestEvent(&s_channel[channel]);
        }
        else
        {
            isError = UART_FALSE;
        }
    }

    return isError;
}

Uart_Flag_t Uart_IsByteWaiting(uint8_t channel)
{
    Uart_Flag_t isWaiting = UART_FALSE; /* Return value */

    /* UD-03, UD-06 */
    if (IsChannelReady(channel) == UART_TRUE)
    {
        if (GetOldestEvent(&s_channel[channel]) <= EVENT_BYTE_MAX)
        {
            isWaiting = UART_TRUE;
        }
    }

    return isWaiting;
}

uint8_t Uart_ReadByte(uint8_t channel)
{
    uint8_t  data = 0U; /* Return value */
    uint16_t event;     /* Oldest event */

    /* UD-03, UD-06 */
    if (IsChannelReady(channel) == UART_TRUE)
    {
        event = GetOldestEvent(&s_channel[channel]);

        if (event <= EVENT_BYTE_MAX)
        {
            data = (uint8_t)event;
            RemoveOldestEvent(&s_channel[channel]);
        }
    }

    return data;
}

/**
 * @brief Interrupt of LPUART1 (UD-11).
 */
void LPUART1_IRQHandler(void)
{
    HandleInterrupt(UART_CHANNEL_0);
    SDK_ISR_EXIT_BARRIER;
}

/**
 * @brief Interrupt of LPUART7 (UD-11).
 */
void LPUART7_IRQHandler(void)
{
    HandleInterrupt(UART_CHANNEL_1);
    SDK_ISR_EXIT_BARRIER;
}

/**
 * @brief Checks whether a channel can be used (UD-03, UD-13).
 * @param[in] channel  Channel number
 * @return UART_TRUE if the channel exists and Uart_Init() succeeded for it, otherwise UART_FALSE
 */
static Uart_Flag_t IsChannelReady(uint8_t channel)
{
    Uart_Flag_t isReady = UART_FALSE; /* Return value */
    Uart_Flag_t copy1;                /* First copy of the flag */
    Uart_Flag_t copy2;                /* Second copy of the flag */

    if (channel < UART_CHANNEL_COUNT)
    {
        copy1 = s_channel[channel].isReady;
        copy2 = s_channel[channel].isReadyMirror;

        if ((copy1 == UART_TRUE) || (copy2 == UART_TRUE))
        {
            /* A wrong bit never makes UART_TRUE, so one right copy is enough. The other one is repaired. */
            s_channel[channel].isReady       = UART_TRUE;
            s_channel[channel].isReadyMirror = UART_TRUE;
            isReady                          = UART_TRUE;
        }
    }

    return isReady;
}

/**
 * @brief Reads a counter (UD-12).
 *
 * If the first two copies are different, one of them is wrong and the third one is
 * right. This is also true if the other side changes the counter in this moment.
 *
 * @param[in] counter  Counter @range not NULL
 * @return Value of the counter
 */
static uint32_t GetCounter(const Counter_t *counter)
{
    const uint32_t copy1 = counter->copy1; /* First copy */
    const uint32_t copy2 = counter->copy2; /* Second copy */
    const uint32_t copy3 = counter->copy3; /* Third copy */

    return (copy1 == copy2) ? copy1 : copy3;
}

/**
 * @brief Changes all copies of a counter (UD-12).
 * @param[out] counter  Counter @range not NULL
 * @param[in]  value    New value
 */
static void SetCounter(Counter_t *counter, uint32_t value)
{
    counter->copy1 = value;
    counter->copy2 = value;
    counter->copy3 = value;
}

/**
 * @brief Returns the oldest received event and leaves it in the buffer (UD-06, UD-10, UD-14).
 * @param[in] buffers  Buffers of the channel @range not NULL
 * @return Received byte, EVENT_ERROR or EVENT_NONE
 */
static uint16_t GetOldestEvent(const Channel_t *buffers)
{
    const uint32_t read  = GetCounter(&buffers->rxRead); /* Counter of the oldest event */
    uint16_t       event = EVENT_NONE;                   /* Return value */

    if (GetCounter(&buffers->rxWritten) != read)
    {
        event = buffers->rxEvents[read % UART_RX_BUFFER_SIZE];

        if (event > EVENT_BYTE_MAX)
        {
            /* Also a byte with a bit error in the upper half */
            event = EVENT_ERROR;
        }
    }

    return event;
}

/**
 * @brief Removes the oldest received event from the buffer (UD-06, UD-10).
 * @param[in,out] buffers  Buffers of the channel, must not be empty @range not NULL
 */
static void RemoveOldestEvent(Channel_t *buffers)
{
    SetCounter(&buffers->rxRead, GetCounter(&buffers->rxRead) + 1U);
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
static void HandleInterrupt(uint8_t channel)
{
    LPUART_Type   *base    = s_hardware[channel].base;         /* Registers @range not NULL */
    Channel_t     *buffers = &s_channel[channel];              /* Buffers of the channel @range not NULL */
    const uint32_t flags   = LPUART_GetStatusFlags(base);      /* State of the UART */
    const uint32_t enabled = LPUART_GetEnabledInterrupts(base); /* Interrupts that are switched on */
    uint32_t       data;                                       /* Received byte with its error flags */

    if ((flags & (uint32_t)kLPUART_RxDataRegFullFlag) != 0U)
    {
        data = base->DATA;

        if ((data & RX_ERROR_FLAGS) != 0U)
        {
            AddEvent(buffers, EVENT_ERROR);
        }
        else
        {
            AddEvent(buffers, (uint16_t)(data & EVENT_BYTE_MAX));
        }
    }
    else if ((flags & (uint32_t)kLPUART_RxOverrunFlag) != 0U)
    {
        (void)LPUART_ClearStatusFlags(base, (uint32_t)kLPUART_RxOverrunFlag);
        AddEvent(buffers, EVENT_ERROR);
    }
    else
    {
        /* Nothing was received */
    }

    if (((flags & (uint32_t)kLPUART_TxDataRegEmptyFlag) != 0U) &&
        ((enabled & (uint32_t)kLPUART_TxDataRegEmptyInterruptEnable) != 0U))
    {
        SendNextByte(buffers, base);
    }
}

/**
 * @brief Appends an event to the receive buffer (UD-09).
 *
 * The last free place always takes an error, so the loss of events is never
 * hidden. If the buffer is full, the event is dropped.
 *
 * @param[in,out] buffers  Buffers of the channel @range not NULL
 * @param[in]     event    Received byte or EVENT_ERROR @range 0 .. EVENT_ERROR
 */
static void AddEvent(Channel_t *buffers, uint16_t event)
{
    const uint32_t written = GetCounter(&buffers->rxWritten);        /* Counter of the new event */
    const uint32_t used    = written - GetCounter(&buffers->rxRead); /* Events in the buffer @range 0 .. UART_RX_BUFFER_SIZE */

    if (used < UART_RX_BUFFER_SIZE)
    {
        buffers->rxEvents[written % UART_RX_BUFFER_SIZE] = (used < (UART_RX_BUFFER_SIZE - 1U)) ? event : EVENT_ERROR;
        SetCounter(&buffers->rxWritten, written + 1U);
    }
}

/**
 * @brief Passes the next byte to the UART, or switches the send interrupt off if there is none (UD-04).
 * @param[in,out] buffers  Buffers of the channel @range not NULL
 * @param[in]     base     Registers @range not NULL
 */
static void SendNextByte(Channel_t *buffers, LPUART_Type *base)
{
    const uint32_t read = GetCounter(&buffers->txRead); /* Counter of the next byte */

    if (GetCounter(&buffers->txWritten) != read)
    {
        LPUART_WriteByte(base, buffers->txBytes[read % UART_TX_BUFFER_SIZE]);
        SetCounter(&buffers->txRead, read + 1U);
    }
    else
    {
        LPUART_DisableInterrupts(base, (uint32_t)kLPUART_TxDataRegEmptyInterruptEnable);
    }
}
