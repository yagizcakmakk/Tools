/**
 * @file  test_uart_driver.c
 * @brief Requirement based tests of uart_driver.c with a simulated UART.
 *
 * stub/ contains the few declarations of NXP's SDK that the driver needs. The
 * driver itself is included, so that a test can change its counters and buffers.
 * The numbers in the test table are the requirements in docs/design_description.md.
 */
#include "uart_driver.c"

#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#define COUNT_OF(array) (sizeof(array) / sizeof((array)[0]))
#define CHECK(condition) check((condition), #condition, __LINE__)

#define RX_INTERRUPTS ((uint32_t)kLPUART_RxDataRegFullInterruptEnable | (uint32_t)kLPUART_RxOverrunInterruptEnable)
#define TX_INTERRUPT  ((uint32_t)kLPUART_TxDataRegEmptyInterruptEnable)

/* What the simulated UART sees from the driver */
typedef struct
{
    uint32_t        flags;                         /* Status flags */
    uint32_t        interrupts;                    /* Interrupts that are switched on in the UART */
    bool            isIrqEnabled;                  /* Interrupt is switched on in the core */
    lpuart_config_t settings;                      /* Settings of the last LPUART_Init() */
    uint32_t        clock;                         /* Clock of the last LPUART_Init() */
    uint8_t         sent[4U * UART_TX_BUFFER_SIZE]; /* Bytes that the driver passed to the UART */
    size_t          sentCount;                     /* Number of these bytes */
} simUart_t;

LPUART_Type         g_lpuart[UART_CHANNEL_COUNT];
static simUart_t       simUart[UART_CHANNEL_COUNT];
static status_t     initResult;                  /* Result of LPUART_Init() */
static unsigned int accessCount;                 /* Calls of SDK functions */
static unsigned int failures;

static void check(bool condition, const char *text, int line)
{
    if (!condition)
    {
        failures++;
        printf("    line %d: %s\n", line, text);
    }
}

/* ---------------------------------------------------------- Simulated SDK */

static simUart_t *getUart(const LPUART_Type *base)
{
    accessCount++;
    return &simUart[(base == LPUART1) ? 0U : 1U];
}

void LPUART_GetDefaultConfig(lpuart_config_t *config)
{
    accessCount++;
    memset(config, 0, sizeof(*config));
    config->isDefault = true;
}

status_t LPUART_Init(LPUART_Type *base, const lpuart_config_t *config, uint32_t srcClock_Hz)
{
    simUart_t *uart = getUart(base);

    CHECK(!uart->isIrqEnabled);
    uart->settings = *config;
    uart->clock = srcClock_Hz;
    uart->flags = 0U;
    uart->interrupts = 0U;
    return initResult;
}

void LPUART_EnableInterrupts(LPUART_Type *base, uint32_t mask)
{
    getUart(base)->interrupts |= mask;
}

void LPUART_DisableInterrupts(LPUART_Type *base, uint32_t mask)
{
    getUart(base)->interrupts &= ~mask;
}

uint32_t LPUART_GetStatusFlags(LPUART_Type *base)
{
    return getUart(base)->flags;
}

status_t LPUART_ClearStatusFlags(LPUART_Type *base, uint32_t mask)
{
    getUart(base)->flags &= ~mask;
    return kStatus_Success;
}

void LPUART_WriteByte(LPUART_Type *base, uint8_t data)
{
    simUart_t *uart = getUart(base);

    uart->sent[uart->sentCount] = data;
    uart->sentCount++;
}

uint32_t CLOCK_GetRootClockFreq(clock_root_t root)
{
    accessCount++;
    return (root == kCLOCK_Root_Lpuart1) ? 24000001U : 24000002U;
}

status_t EnableIRQ(IRQn_Type interrupt)
{
    accessCount++;
    simUart[(interrupt == LPUART1_IRQn) ? 0U : 1U].isIrqEnabled = true;
    return kStatus_Success;
}

status_t DisableIRQ(IRQn_Type interrupt)
{
    accessCount++;
    simUart[(interrupt == LPUART1_IRQn) ? 0U : 1U].isIrqEnabled = false;
    return kStatus_Success;
}

/* ---------------------------------------------------------- Helpers */

/* State after a reset, no channel is ready */
static void setUp(void)
{
    memset(channels, 0, sizeof(channels));
    memset(simUart, 0, sizeof(simUart));
    initResult = kStatus_Success;
}

static void setUpAndInit(void)
{
    setUp();
    CHECK(uartInit(UART_CHANNEL_0, 115200U) == UART_TRUE);
    CHECK(uartInit(UART_CHANNEL_1, 9600U) == UART_TRUE);
}

static void runInterrupt(uint8_t channel)
{
    CHECK(simUart[channel].isIrqEnabled);
    if (channel == UART_CHANNEL_0)
    {
        LPUART1_IRQHandler();
    }
    else
    {
        LPUART7_IRQHandler();
    }
}

/* The UART received a byte. data can contain error flags of the data register. */
static void arrive(uint8_t channel, uint32_t data)
{
    g_lpuart[channel].DATA = data;
    simUart[channel].flags |= (uint32_t)kLPUART_RxDataRegFullFlag;
    runInterrupt(channel);
    simUart[channel].flags &= ~(uint32_t)kLPUART_RxDataRegFullFlag;
}

/* The UART can take a byte to send */
static void becomeEmpty(uint8_t channel)
{
    simUart[channel].flags |= (uint32_t)kLPUART_TxDataRegEmptyFlag;
    runInterrupt(channel);
    simUart[channel].flags &= ~(uint32_t)kLPUART_TxDataRegEmptyFlag;
}

static bool isNothingWaiting(uint8_t channel)
{
    uint16_t event;

    return uartRead(channel, &event, 1U) == 0U;
}

static bool isNextByte(uint8_t channel, uint8_t data)
{
    uint16_t event = UART_EVENT_ERROR;

    return (uartRead(channel, &event, 1U) == 1U) && (event == data);
}

static bool isNextError(uint8_t channel)
{
    uint16_t event = 0U;

    return (uartRead(channel, &event, 1U) == 1U) && (event > UART_EVENT_BYTE_MAX);
}

/* ---------------------------------------------------------- Setup */

static void initStartsBothChannels(void)
{
    uint8_t channel;

    setUpAndInit();
    CHECK((simUart[0].settings.baudRate_Bps == 115200U) && (simUart[0].clock == 24000001U));
    CHECK((simUart[1].settings.baudRate_Bps == 9600U) && (simUart[1].clock == 24000002U));

    for (channel = 0U; channel < UART_CHANNEL_COUNT; channel++)
    {
        CHECK(simUart[channel].settings.enableTx && simUart[channel].settings.enableRx && simUart[channel].settings.isDefault);
        CHECK(simUart[channel].interrupts == RX_INTERRUPTS);
        CHECK(simUart[channel].isIrqEnabled);
        CHECK(isNothingWaiting(channel));
    }
}

static void initEmptiesTheBuffers(void)
{
    static const uint8_t data[] = {1U, 2U};

    setUpAndInit();
    arrive(UART_CHANNEL_0, 0x55U);
    arrive(UART_CHANNEL_0, LPUART_DATA_FRETSC_MASK);
    CHECK(uartWrite(UART_CHANNEL_0, data, 2U) == UART_TRUE);

    CHECK(uartInit(UART_CHANNEL_0, 921600U) == UART_TRUE);
    CHECK(simUart[0].settings.baudRate_Bps == 921600U);
    CHECK(isNothingWaiting(UART_CHANNEL_0));
    CHECK(uartWrite(UART_CHANNEL_0, &data[1], 1U) == UART_TRUE);
    becomeEmpty(UART_CHANNEL_0);
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 1U) && (simUart[0].sent[0] == 2U));

    /* Also after bytes have been read and sent, and with the lowest baud rate */
    arrive(UART_CHANNEL_0, 0x55U);
    CHECK(isNextByte(UART_CHANNEL_0, 0x55U));
    CHECK(uartInit(UART_CHANNEL_0, 1U) == UART_TRUE);
    CHECK(isNothingWaiting(UART_CHANNEL_0));
    CHECK(uartWrite(UART_CHANNEL_0, data, 1U) == UART_TRUE);
    becomeEmpty(UART_CHANNEL_0);
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 2U) && (simUart[0].sent[1] == 1U));
}

static void initRejectsUnknownChannel(void)
{
    setUp();
    accessCount = 0U;
    CHECK(uartInit(UART_CHANNEL_COUNT, 115200U) == UART_FALSE);
    CHECK(uartInit(255U, 115200U) == UART_FALSE);
    CHECK(accessCount == 0U);
}

static void initFailureSwitchesTheChannelOff(void)
{
    static const uint8_t data = 1U;

    setUpAndInit();
    CHECK(uartInit(UART_CHANNEL_0, 0U) == UART_FALSE);
    CHECK((!simUart[0].isIrqEnabled) && (uartWrite(UART_CHANNEL_0, &data, 1U) == UART_FALSE));

    setUpAndInit();
    initResult = kStatus_Fail;
    CHECK(uartInit(UART_CHANNEL_0, 100000000U) == UART_FALSE);
    CHECK((!simUart[0].isIrqEnabled) && (uartWrite(UART_CHANNEL_0, &data, 1U) == UART_FALSE));

    /* The other channel is not affected */
    CHECK(simUart[1].isIrqEnabled && (uartWrite(UART_CHANNEL_1, &data, 1U) == UART_TRUE));
}

static void notReadyDoesNotAccessTheHardware(void)
{
    static const uint8_t numbers[] = {UART_CHANNEL_0, UART_CHANNEL_1, UART_CHANNEL_COUNT, 255U};
    static const uint8_t data = 1U;
    size_t i;

    setUp();
    accessCount = 0U;
    for (i = 0U; i < COUNT_OF(numbers); i++)
    {
        CHECK(uartWrite(numbers[i], &data, 1U) == UART_FALSE);
        CHECK(isNextError(numbers[i]));
        CHECK(isNextError(numbers[i]));     /* Every call reports it */
    }
    CHECK(accessCount == 0U);
}

/* ---------------------------------------------------------- Send */

static void writeSendsInTheBackground(void)
{
    uint8_t data[] = {0x11U, 0x22U, 0x33U};
    static const uint8_t expected[] = {0x11U, 0x22U, 0x33U, 0x33U};

    setUpAndInit();
    CHECK(uartWrite(UART_CHANNEL_0, data, 3U) == UART_TRUE);
    CHECK((simUart[0].sentCount == 0U) && (simUart[0].interrupts == (RX_INTERRUPTS | TX_INTERRUPT)));
    becomeEmpty(UART_CHANNEL_0);
    CHECK(simUart[0].sentCount == 1U);

    /* The next bytes follow the ones that still wait, and the array can be used again */
    CHECK(uartWrite(UART_CHANNEL_0, &data[2], 1U) == UART_TRUE);
    memset(data, 0, sizeof(data));
    becomeEmpty(UART_CHANNEL_0);
    becomeEmpty(UART_CHANNEL_0);
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 4U) && (memcmp(simUart[0].sent, expected, 4U) == 0));

    /* Nothing left: the interrupt is switched off, a new byte switches it on again */
    CHECK(simUart[0].interrupts == (RX_INTERRUPTS | TX_INTERRUPT));
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 4U) && (simUart[0].interrupts == RX_INTERRUPTS));
    becomeEmpty(UART_CHANNEL_0);
    CHECK(simUart[0].sentCount == 4U);
    CHECK(uartWrite(UART_CHANNEL_0, expected, 1U) == UART_TRUE);
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 5U) && (simUart[0].sent[4] == 0x11U));
    CHECK((simUart[1].sentCount == 0U) && (simUart[1].interrupts == RX_INTERRUPTS));
}

static void writeTakesAllOrNothing(void)
{
    static uint8_t data[UART_TX_BUFFER_SIZE + 1U];
    size_t i;

    setUpAndInit();
    for (i = 0U; i < COUNT_OF(data); i++)
    {
        data[i] = (uint8_t)((i * 7U) + (i >> 8U));
    }

    CHECK(uartWrite(UART_CHANNEL_1, data, UART_TX_BUFFER_SIZE + 1U) == UART_FALSE);
    CHECK(uartWrite(UART_CHANNEL_1, NULL, 1U) == UART_FALSE);
    CHECK(simUart[1].interrupts == RX_INTERRUPTS);
    CHECK(uartWrite(UART_CHANNEL_1, data, UART_TX_BUFFER_SIZE) == UART_TRUE);
    CHECK(uartWrite(UART_CHANNEL_1, data, 1U) == UART_FALSE);
    CHECK(uartWrite(UART_CHANNEL_1, data, 0U) == UART_TRUE);
    becomeEmpty(UART_CHANNEL_1);
    CHECK(uartWrite(UART_CHANNEL_1, data, 2U) == UART_FALSE);
    CHECK(uartWrite(UART_CHANNEL_1, &data[UART_TX_BUFFER_SIZE], 1U) == UART_TRUE);

    for (i = 0U; i < (UART_TX_BUFFER_SIZE + 5U); i++)
    {
        becomeEmpty(UART_CHANNEL_1);
    }
    CHECK((simUart[1].sentCount == sizeof(data)) && (memcmp(simUart[1].sent, data, sizeof(data)) == 0));
}

/* ---------------------------------------------------------- Receive */

static void receiveKeepsTheOrder(void)
{
    uint32_t i;

    setUpAndInit();
    for (i = 0U; i < 256U; i++)
    {
        arrive(UART_CHANNEL_0, i);
        arrive(UART_CHANNEL_1, 255U - i);
    }
    for (i = 0U; i < 256U; i++)
    {
        CHECK(isNextByte(UART_CHANNEL_0, (uint8_t)i));
        CHECK(isNextByte(UART_CHANNEL_1, (uint8_t)(255U - i)));
    }
    CHECK(isNothingWaiting(UART_CHANNEL_0) && isNothingWaiting(UART_CHANNEL_1));
}

static void receiveReadsSeveralEvents(void)
{
    uint16_t events[4] = {0U, 0U, 0U, 0xEEEEU};

    /* Not more than the size, the others stay */
    setUpAndInit();
    arrive(UART_CHANNEL_0, 0x01U);
    arrive(UART_CHANNEL_0, LPUART_DATA_FRETSC_MASK);
    arrive(UART_CHANNEL_0, 0x03U);
    arrive(UART_CHANNEL_0, 0x04U);
    CHECK(uartRead(UART_CHANNEL_0, events, 3U) == 3U);
    CHECK((events[0] == 0x01U) && (events[1] == UART_EVENT_ERROR) && (events[2] == 0x03U) && (events[3] == 0xEEEEU));

    /* Fewer than the size */
    arrive(UART_CHANNEL_0, 0x05U);
    CHECK(uartRead(UART_CHANNEL_0, events, 3U) == 2U);
    CHECK((events[0] == 0x04U) && (events[1] == 0x05U));
    CHECK(uartRead(UART_CHANNEL_0, events, 3U) == 0U);
}

static void receiveReportsDamagedByteAtItsPlace(void)
{
    static const uint32_t errors[] = {LPUART_DATA_NOISY_MASK, LPUART_DATA_PARITYE_MASK, LPUART_DATA_FRETSC_MASK};
    size_t i;

    setUpAndInit();
    for (i = 0U; i < COUNT_OF(errors); i++)
    {
        arrive(UART_CHANNEL_0, 0x41U);
        arrive(UART_CHANNEL_0, 0x42U | errors[i]);
        arrive(UART_CHANNEL_0, 0x43U);
    }
    for (i = 0U; i < COUNT_OF(errors); i++)
    {
        CHECK(isNextByte(UART_CHANNEL_0, 0x41U));
        CHECK(isNextError(UART_CHANNEL_0));
        CHECK(isNextByte(UART_CHANNEL_0, 0x43U));
    }
    CHECK(isNothingWaiting(UART_CHANNEL_0) && isNothingWaiting(UART_CHANNEL_1));
}

static void receiveReportsOverrunAfterTheBytesBefore(void)
{
    setUpAndInit();
    simUart[0].flags = (uint32_t)kLPUART_RxOverrunFlag;
    arrive(UART_CHANNEL_0, 0x01U);
    CHECK((simUart[0].flags & (uint32_t)kLPUART_RxOverrunFlag) != 0U);
    arrive(UART_CHANNEL_0, 0x02U);
    CHECK((simUart[0].flags & (uint32_t)kLPUART_RxOverrunFlag) != 0U);
    runInterrupt(UART_CHANNEL_0);
    CHECK((simUart[0].flags & (uint32_t)kLPUART_RxOverrunFlag) == 0U);
    arrive(UART_CHANNEL_0, 0x03U);

    CHECK(isNextByte(UART_CHANNEL_0, 0x01U));
    CHECK(isNextByte(UART_CHANNEL_0, 0x02U));
    CHECK(isNextError(UART_CHANNEL_0));
    CHECK(isNextByte(UART_CHANNEL_0, 0x03U));
    CHECK(isNothingWaiting(UART_CHANNEL_0));
}

static void receiveReportsLossWhenTheBufferIsFull(void)
{
    uint32_t i;

    setUpAndInit();
    for (i = 0U; i < (UART_RX_BUFFER_SIZE + 10U); i++)
    {
        arrive(UART_CHANNEL_0, i & 0xFFU);
    }
    CHECK(isNextByte(UART_CHANNEL_0, 0U));
    CHECK(isNextByte(UART_CHANNEL_0, 1U));
    arrive(UART_CHANNEL_0, 0xA5U);
    for (i = 2U; i < (UART_RX_BUFFER_SIZE - 1U); i++)
    {
        CHECK(isNextByte(UART_CHANNEL_0, (uint8_t)i));
    }
    CHECK(isNextError(UART_CHANNEL_0));
    CHECK(isNextByte(UART_CHANNEL_0, 0xA5U));
    CHECK(isNothingWaiting(UART_CHANNEL_0));
}

static void interruptHandlesOneByteInEachDirection(void)
{
    static const uint8_t data[] = {0x0AU, 0x0BU};

    setUpAndInit();
    CHECK(uartWrite(UART_CHANNEL_0, data, 2U) == UART_TRUE);
    simUart[0].flags = (uint32_t)kLPUART_RxDataRegFullFlag | (uint32_t)kLPUART_TxDataRegEmptyFlag;
    g_lpuart[0].DATA = 0x77U;
    runInterrupt(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 1U) && (simUart[0].sent[0] == 0x0AU));
    CHECK(isNextByte(UART_CHANNEL_0, 0x77U) && isNothingWaiting(UART_CHANNEL_0));

    /* Nothing to do */
    simUart[0].flags = 0U;
    runInterrupt(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 1U) && isNothingWaiting(UART_CHANNEL_0));
}

static void countersCanWrapAround(void)
{
    static uint8_t data[UART_TX_BUFFER_SIZE];
    size_t i;

    setUpAndInit();
    channels[0].rxWritten = UINT32_MAX - 5U;
    channels[0].rxRead = UINT32_MAX - 5U;
    channels[0].txWritten = UINT32_MAX - 5U;
    channels[0].txRead = UINT32_MAX - 5U;

    for (i = 0U; i < COUNT_OF(data); i++)
    {
        data[i] = (uint8_t)(i ^ (i >> 8U));
        arrive(UART_CHANNEL_0, data[i]);
    }
    CHECK(uartWrite(UART_CHANNEL_0, data, UART_TX_BUFFER_SIZE) == UART_TRUE);
    CHECK(uartWrite(UART_CHANNEL_0, data, 1U) == UART_FALSE);
    for (i = 0U; i < (UART_RX_BUFFER_SIZE - 1U); i++)
    {
        CHECK(isNextByte(UART_CHANNEL_0, data[i]));
        becomeEmpty(UART_CHANNEL_0);
    }
    CHECK(isNextError(UART_CHANNEL_0) && isNothingWaiting(UART_CHANNEL_0));
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == sizeof(data)) && (memcmp(simUart[0].sent, data, sizeof(data)) == 0));
}

/* ---------------------------------------------------------- Single bit errors (SEU) */

/*
 * State in which the bits change: both buffers have been filled once completely with the byte OLD_BYTE, then the bytes
 * 1 to WAITING arrived and were written. The bytes WAITING + 1 to 2 * WAITING follow after the bit error.
 */
#define OLD_BYTE 0xEEU
#define WAITING  25U

static channel_t start;

static void setUpSeu(void)
{
    static uint8_t old[UART_TX_BUFFER_SIZE];
    uint8_t data;
    size_t i;

    setUpAndInit();
    memset(old, (int)OLD_BYTE, sizeof(old));
    CHECK(uartWrite(UART_CHANNEL_0, old, UART_TX_BUFFER_SIZE) == UART_TRUE);
    for (i = 0U; i < UART_TX_BUFFER_SIZE; i++)
    {
        becomeEmpty(UART_CHANNEL_0);
        arrive(UART_CHANNEL_0, OLD_BYTE);
        CHECK(isNextByte(UART_CHANNEL_0, OLD_BYTE));
    }
    for (data = 1U; data <= WAITING; data++)
    {
        arrive(UART_CHANNEL_0, data);
        CHECK(uartWrite(UART_CHANNEL_0, &data, 1U) == UART_TRUE);
    }
    start = channels[0];
}

static void flipBit(size_t bit)
{
    ((uint8_t *)&channels[0])[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
}

/* Goes back to the state of setUpSeu(), changes one bit, and lets the next bytes arrive and be written */
static void continueWithWrongBit(size_t bit)
{
    uint8_t data;

    channels[0] = start;
    simUart[0].sentCount = 0U;
    flipBit(bit);
    for (data = WAITING + 1U; data <= (2U * WAITING); data++)
    {
        arrive(UART_CHANNEL_0, data);
        CHECK(uartWrite(UART_CHANNEL_0, &data, 1U) == UART_TRUE);
    }
}

/* All bytes are received and sent once and in the right order. damaged is the only one that may differ, 0 for none. */
static void checkBytes(uint8_t damaged)
{
    uint8_t data;

    for (data = 1U; data <= (2U * WAITING); data++)
    {
        CHECK(isNextByte(UART_CHANNEL_0, data) || (data == damaged));
        becomeEmpty(UART_CHANNEL_0);
        CHECK((simUart[0].sentCount == data) && ((simUart[0].sent[data - 1U] == data) || (data == damaged)));
    }
    CHECK(isNothingWaiting(UART_CHANNEL_0));
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == (2U * WAITING)) && (simUart[0].interrupts == RX_INTERRUPTS));
}

/* Receives and sends everything that is left. The bytes keep their order, and no old byte comes again. */
static void checkNoOldBytes(void)
{
    uint16_t event;
    uint16_t last = 0U;
    size_t i;

    for (i = 0U; (i <= UART_RX_BUFFER_SIZE) && (uartRead(UART_CHANNEL_0, &event, 1U) == 1U); i++)
    {
        CHECK((event > UART_EVENT_BYTE_MAX) || ((event > last) && (event <= WAITING)));
        last = (event > UART_EVENT_BYTE_MAX) ? last : event;
    }
    CHECK(i <= UART_RX_BUFFER_SIZE);

    for (i = 0U; (i <= UART_TX_BUFFER_SIZE) && ((simUart[0].interrupts & TX_INTERRUPT) != 0U); i++)
    {
        becomeEmpty(UART_CHANNEL_0);
    }
    CHECK(i <= UART_TX_BUFFER_SIZE);
    last = 0U;
    for (i = 0U; i < simUart[0].sentCount; i++)
    {
        CHECK((simUart[0].sent[i] == 0U) || ((simUart[0].sent[i] > last) && (simUart[0].sent[i] <= WAITING)));
        last = (simUart[0].sent[i] == 0U) ? last : simUart[0].sent[i];
    }
}

static void seuCounters(void)
{
    const size_t first = 8U * offsetof(channel_t, rxWritten);
    static const uint8_t next[] = {0xA1U, 0xA2U, 0xA3U};
    size_t bit;
    size_t i;

    setUpSeu();
    for (bit = first; bit < (8U * offsetof(channel_t, rxEvents)); bit++)
    {
        channels[0] = start;
        simUart[0].sentCount = 0U;
        simUart[0].interrupts = RX_INTERRUPTS | TX_INTERRUPT;
        flipBit(bit);
        checkNoOldBytes();

        /* The channel works again */
        simUart[0].sentCount = 0U;
        CHECK(uartWrite(UART_CHANNEL_0, next, 3U) == UART_TRUE);
        for (i = 0U; i < 3U; i++)
        {
            arrive(UART_CHANNEL_0, next[i]);
            CHECK(isNextByte(UART_CHANNEL_0, next[i]));
            becomeEmpty(UART_CHANNEL_0);
        }
        CHECK((simUart[0].sentCount == 3U) && (memcmp(simUart[0].sent, next, 3U) == 0));
    }
}

static void seuCounterWhileTheBufferIsUsed(void)
{
    static const uint8_t bytes[UART_TX_BUFFER_SIZE + 1U] = {0U};
    const uint8_t data = 0xA1U;

    /* The interrupt drops bytes until uartRead() has found the wrong counter and reported one error */
    setUpSeu();
    channels[0].rxWritten ^= 0x80000000U;
    arrive(UART_CHANNEL_0, 0x55U);
    CHECK(isNextError(UART_CHANNEL_0));
    CHECK(isNothingWaiting(UART_CHANNEL_0));
    arrive(UART_CHANNEL_0, 0x56U);
    CHECK(isNextByte(UART_CHANNEL_0, 0x56U));

    /* The interrupt switches itself off until uartWrite() has found the wrong counter */
    simUart[0].sentCount = 0U;
    channels[0].txWritten ^= 0x80000000U;
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 0U) && (simUart[0].interrupts == RX_INTERRUPTS));
    CHECK(uartWrite(UART_CHANNEL_0, &data, 1U) == UART_TRUE);
    becomeEmpty(UART_CHANNEL_0);
    becomeEmpty(UART_CHANNEL_0);
    CHECK((simUart[0].sentCount == 1U) && (simUart[0].sent[0] == data));

    /* After that the whole buffer is free, and not more than that */
    channels[0].txRead ^= 0x80000000U;
    CHECK(uartWrite(UART_CHANNEL_0, bytes, UART_TX_BUFFER_SIZE + 1U) == UART_FALSE);
    CHECK(uartWrite(UART_CHANNEL_0, bytes, UART_TX_BUFFER_SIZE) == UART_TRUE);
}

static void seuCounterAfterReadingSeveralEvents(void)
{
    uint16_t events[4];
    size_t i;

    /* The counter goes back to events that were read in one call: they are errors, not the old bytes */
    setUpAndInit();
    for (i = 0U; i < 4U; i++)
    {
        arrive(UART_CHANNEL_0, 0x55U);
    }
    CHECK(uartRead(UART_CHANNEL_0, events, 4U) == 4U);
    channels[0].rxRead ^= 4U;
    for (i = 0U; i < 4U; i++)
    {
        CHECK(isNextError(UART_CHANNEL_0));
    }
    CHECK(isNothingWaiting(UART_CHANNEL_0));
}

static void seuReadyFlag(void)
{
    static const uint8_t data = 1U;
    size_t bit;

    for (bit = 0U; bit < (8U * sizeof(uartFlag_t)); bit++)
    {
        /* The channel is switched off, this is reported until it is set up again */
        setUpAndInit();
        flipBit(bit);
        CHECK(isNextError(UART_CHANNEL_0) && isNextError(UART_CHANNEL_0));
        CHECK(uartWrite(UART_CHANNEL_0, &data, 1U) == UART_FALSE);
        CHECK(uartInit(UART_CHANNEL_0, 115200U) == UART_TRUE);
        CHECK(isNothingWaiting(UART_CHANNEL_0));

        /* A wrong bit does not switch a channel on */
        CHECK(uartInit(UART_CHANNEL_0, 0U) == UART_FALSE);
        flipBit(bit);
        CHECK(isNextError(UART_CHANNEL_0));
    }
}

static void seuReceivedEvents(void)
{
    const size_t first = 8U * offsetof(channel_t, rxEvents);
    uint8_t damaged;
    size_t bit;

    /* Only the byte with the wrong bit is affected: it is another byte, or an error is reported for it */
    setUpSeu();
    for (bit = 0U; bit < (16U * UART_RX_BUFFER_SIZE); bit++)
    {
        continueWithWrongBit(first + bit);
        damaged = (uint8_t)(((bit / 16U) < WAITING) ? ((bit / 16U) + 1U) : 0U);
        checkBytes(damaged);
    }

    /* A wrong bit never turns an error into a byte */
    for (bit = 0U; bit < 16U; bit++)
    {
        setUpAndInit();
        arrive(UART_CHANNEL_0, LPUART_DATA_FRETSC_MASK);
        arrive(UART_CHANNEL_0, 0x55U);
        ((uint8_t *)&channels[0].rxEvents[0])[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
        CHECK(isNextError(UART_CHANNEL_0));
        CHECK(isNextByte(UART_CHANNEL_0, 0x55U));
    }
}

static void seuBytesToSend(void)
{
    const size_t first = 8U * offsetof(channel_t, txBytes);
    size_t bit;

    /* Only the byte with the wrong bit is affected */
    setUpSeu();
    for (bit = 0U; bit < (8U * UART_TX_BUFFER_SIZE); bit++)
    {
        continueWithWrongBit(first + bit);
        checkBytes((uint8_t)(((bit / 8U) < WAITING) ? ((bit / 8U) + 1U) : 0U));
    }
}

/* ---------------------------------------------------------- Test table */

typedef struct
{
    void (*run)(void);
    const char *name;
    const char *requirements;
} test_t;

#define TEST(function, requirements) {function, #function, requirements}

static const test_t tests[] =
{
    TEST(initStartsBothChannels, "UD-01"),
    TEST(initEmptiesTheBuffers, "UD-01"),
    TEST(initRejectsUnknownChannel, "UD-02"),
    TEST(initFailureSwitchesTheChannelOff, "UD-02, UD-03"),
    TEST(notReadyDoesNotAccessTheHardware, "UD-03"),
    TEST(writeSendsInTheBackground, "UD-04"),
    TEST(writeTakesAllOrNothing, "UD-05"),
    TEST(receiveKeepsTheOrder, "UD-06"),
    TEST(receiveReadsSeveralEvents, "UD-06, UD-10"),
    TEST(receiveReportsDamagedByteAtItsPlace, "UD-07"),
    TEST(receiveReportsOverrunAfterTheBytesBefore, "UD-08"),
    TEST(receiveReportsLossWhenTheBufferIsFull, "UD-09"),
    TEST(interruptHandlesOneByteInEachDirection, "UD-11"),
    TEST(countersCanWrapAround, "UD-04, UD-05, UD-06, UD-09"),
    TEST(seuCounters, "UD-12, UD-15"),
    TEST(seuCounterWhileTheBufferIsUsed, "UD-12"),
    TEST(seuCounterAfterReadingSeveralEvents, "UD-15"),
    TEST(seuReadyFlag, "UD-03"),
    TEST(seuReceivedEvents, "UD-14"),
    TEST(seuBytesToSend, "UD-14")
};

int main(void)
{
    unsigned int failedTests = 0U;
    unsigned int before;
    size_t i;

    for (i = 0U; i < COUNT_OF(tests); i++)
    {
        before = failures;
        tests[i].run();
        printf("%s  %-46s %s\n", (failures == before) ? "PASS" : "FAIL", tests[i].name, tests[i].requirements);
        failedTests += (failures == before) ? 0U : 1U;
    }
    printf("\n%u tests, %u failed\n", (unsigned int)COUNT_OF(tests), failedTests);

    return (failedTests == 0U) ? 0 : 1;
}
