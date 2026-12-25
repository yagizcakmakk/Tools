/**
 * @file  test_uart_driver.c
 * @brief Requirement based tests of uart_driver.c with a simulated UART.
 *
 * stub/ contains the few declarations of NXP's SDK that the driver needs. The
 * driver itself is included, so that a test can change its counters and buffers.
 * The numbers in the test table are the requirements in README.md.
 */
#include "uart_driver.c"

#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#define COUNT_OF(array) (sizeof(array) / sizeof((array)[0]))
#define CHECK(condition) Check((condition), #condition, __LINE__)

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
} Uart_t;

LPUART_Type         g_lpuart[UART_CHANNEL_COUNT];
static Uart_t       s_uart[UART_CHANNEL_COUNT];
static status_t     s_initResult;                  /* Result of LPUART_Init() */
static unsigned int s_accessCount;                 /* Calls of SDK functions */
static unsigned int s_failures;

static void Check(bool condition, const char *text, int line)
{
    if (!condition)
    {
        s_failures++;
        printf("    line %d: %s\n", line, text);
    }
}

/* ---------------------------------------------------------- Simulated SDK */

static Uart_t *GetUart(const LPUART_Type *base)
{
    s_accessCount++;
    return &s_uart[(base == LPUART1) ? 0U : 1U];
}

void LPUART_GetDefaultConfig(lpuart_config_t *config)
{
    s_accessCount++;
    memset(config, 0, sizeof(*config));
    config->isDefault = true;
}

status_t LPUART_Init(LPUART_Type *base, const lpuart_config_t *config, uint32_t srcClock_Hz)
{
    Uart_t *uart = GetUart(base);

    CHECK(!uart->isIrqEnabled);
    uart->settings = *config;
    uart->clock = srcClock_Hz;
    uart->flags = 0U;
    uart->interrupts = 0U;
    return s_initResult;
}

void LPUART_EnableInterrupts(LPUART_Type *base, uint32_t mask)
{
    GetUart(base)->interrupts |= mask;
}

void LPUART_DisableInterrupts(LPUART_Type *base, uint32_t mask)
{
    GetUart(base)->interrupts &= ~mask;
}

uint32_t LPUART_GetEnabledInterrupts(LPUART_Type *base)
{
    return GetUart(base)->interrupts;
}

uint32_t LPUART_GetStatusFlags(LPUART_Type *base)
{
    return GetUart(base)->flags;
}

status_t LPUART_ClearStatusFlags(LPUART_Type *base, uint32_t mask)
{
    GetUart(base)->flags &= ~mask;
    return kStatus_Success;
}

void LPUART_WriteByte(LPUART_Type *base, uint8_t data)
{
    Uart_t *uart = GetUart(base);

    uart->sent[uart->sentCount] = data;
    uart->sentCount++;
}

uint32_t CLOCK_GetRootClockFreq(clock_root_t root)
{
    s_accessCount++;
    return (root == kCLOCK_Root_Lpuart1) ? 24000001U : 24000002U;
}

status_t EnableIRQ(IRQn_Type interrupt)
{
    s_accessCount++;
    s_uart[(interrupt == LPUART1_IRQn) ? 0U : 1U].isIrqEnabled = true;
    return kStatus_Success;
}

status_t DisableIRQ(IRQn_Type interrupt)
{
    s_accessCount++;
    s_uart[(interrupt == LPUART1_IRQn) ? 0U : 1U].isIrqEnabled = false;
    return kStatus_Success;
}

/* ---------------------------------------------------------- Helpers */

/* State after a reset, no channel is ready */
static void SetUp(void)
{
    memset(s_channel, 0, sizeof(s_channel));
    memset(s_uart, 0, sizeof(s_uart));
    s_initResult = kStatus_Success;
}

static void SetUpAndInit(void)
{
    SetUp();
    CHECK(Uart_Init(UART_CHANNEL_0, 115200U) == UART_TRUE);
    CHECK(Uart_Init(UART_CHANNEL_1, 9600U) == UART_TRUE);
}

static void RunInterrupt(uint8_t channel)
{
    CHECK(s_uart[channel].isIrqEnabled);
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
static void Arrive(uint8_t channel, uint32_t data)
{
    g_lpuart[channel].DATA = data;
    s_uart[channel].flags |= (uint32_t)kLPUART_RxDataRegFullFlag;
    RunInterrupt(channel);
    s_uart[channel].flags &= ~(uint32_t)kLPUART_RxDataRegFullFlag;
}

/* The UART can take a byte to send */
static void BecomeEmpty(uint8_t channel)
{
    s_uart[channel].flags |= (uint32_t)kLPUART_TxDataRegEmptyFlag;
    RunInterrupt(channel);
    s_uart[channel].flags &= ~(uint32_t)kLPUART_TxDataRegEmptyFlag;
}

static bool IsNothingWaiting(uint8_t channel)
{
    return (Uart_ReadAndClearError(channel) == UART_FALSE) && (Uart_IsByteWaiting(channel) == UART_FALSE) &&
           (Uart_ReadByte(channel) == 0U);
}

static bool IsNextByte(uint8_t channel, uint8_t data)
{
    return (Uart_ReadAndClearError(channel) == UART_FALSE) && (Uart_IsByteWaiting(channel) == UART_TRUE) &&
           (Uart_ReadByte(channel) == data);
}

/* An error is waiting, no byte can be read before it was cleared */
static bool IsNextError(uint8_t channel)
{
    return (Uart_IsByteWaiting(channel) == UART_FALSE) && (Uart_ReadByte(channel) == 0U) &&
           (Uart_ReadAndClearError(channel) == UART_TRUE);
}

/* ---------------------------------------------------------- Setup */

static void Init_StartsBothChannels(void)
{
    uint8_t channel;

    SetUpAndInit();
    CHECK((s_uart[0].settings.baudRate_Bps == 115200U) && (s_uart[0].clock == 24000001U));
    CHECK((s_uart[1].settings.baudRate_Bps == 9600U) && (s_uart[1].clock == 24000002U));

    for (channel = 0U; channel < UART_CHANNEL_COUNT; channel++)
    {
        CHECK(s_uart[channel].settings.enableTx && s_uart[channel].settings.enableRx && s_uart[channel].settings.isDefault);
        CHECK(s_uart[channel].interrupts == RX_INTERRUPTS);
        CHECK(s_uart[channel].isIrqEnabled);
        CHECK(IsNothingWaiting(channel));
    }
}

static void Init_EmptiesTheBuffers(void)
{
    static const uint8_t data[] = {1U, 2U};

    SetUpAndInit();
    Arrive(UART_CHANNEL_0, 0x55U);
    Arrive(UART_CHANNEL_0, LPUART_DATA_FRETSC_MASK);
    CHECK(Uart_Write(UART_CHANNEL_0, data, 2U) == UART_TRUE);

    CHECK(Uart_Init(UART_CHANNEL_0, 921600U) == UART_TRUE);
    CHECK(s_uart[0].settings.baudRate_Bps == 921600U);
    CHECK(IsNothingWaiting(UART_CHANNEL_0));
    CHECK(Uart_Write(UART_CHANNEL_0, &data[1], 1U) == UART_TRUE);
    BecomeEmpty(UART_CHANNEL_0);
    BecomeEmpty(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == 1U) && (s_uart[0].sent[0] == 2U));

    /* Also after bytes have been read and sent, and with the lowest baud rate */
    Arrive(UART_CHANNEL_0, 0x55U);
    CHECK(IsNextByte(UART_CHANNEL_0, 0x55U));
    CHECK(Uart_Init(UART_CHANNEL_0, 1U) == UART_TRUE);
    CHECK(IsNothingWaiting(UART_CHANNEL_0));
    CHECK(Uart_Write(UART_CHANNEL_0, data, 1U) == UART_TRUE);
    BecomeEmpty(UART_CHANNEL_0);
    BecomeEmpty(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == 2U) && (s_uart[0].sent[1] == 1U));
}

static void Init_RejectsUnknownChannel(void)
{
    SetUp();
    s_accessCount = 0U;
    CHECK(Uart_Init(UART_CHANNEL_COUNT, 115200U) == UART_FALSE);
    CHECK(Uart_Init(255U, 115200U) == UART_FALSE);
    CHECK(s_accessCount == 0U);
}

static void Init_FailureSwitchesTheChannelOff(void)
{
    static const uint8_t data = 1U;

    SetUpAndInit();
    CHECK(Uart_Init(UART_CHANNEL_0, 0U) == UART_FALSE);
    CHECK((!s_uart[0].isIrqEnabled) && (Uart_Write(UART_CHANNEL_0, &data, 1U) == UART_FALSE));

    SetUpAndInit();
    s_initResult = kStatus_Fail;
    CHECK(Uart_Init(UART_CHANNEL_0, 100000000U) == UART_FALSE);
    CHECK((!s_uart[0].isIrqEnabled) && (Uart_Write(UART_CHANNEL_0, &data, 1U) == UART_FALSE));

    /* The other channel is not affected */
    CHECK(s_uart[1].isIrqEnabled && (Uart_Write(UART_CHANNEL_1, &data, 1U) == UART_TRUE));
}

static void NotReady_DoesNotAccessTheHardware(void)
{
    static const uint8_t channels[] = {UART_CHANNEL_0, UART_CHANNEL_1, UART_CHANNEL_COUNT, 255U};
    static const uint8_t data = 1U;
    size_t i;

    SetUp();
    s_accessCount = 0U;
    for (i = 0U; i < COUNT_OF(channels); i++)
    {
        CHECK(Uart_Write(channels[i], &data, 1U) == UART_FALSE);
        CHECK(Uart_ReadAndClearError(channels[i]) == UART_TRUE);
        CHECK(Uart_ReadAndClearError(channels[i]) == UART_TRUE);
        CHECK(Uart_IsByteWaiting(channels[i]) == UART_FALSE);
        CHECK(Uart_ReadByte(channels[i]) == 0U);
    }
    CHECK(s_accessCount == 0U);
}

/* ---------------------------------------------------------- Send */

static void Write_SendsInTheBackground(void)
{
    uint8_t data[] = {0x11U, 0x22U, 0x33U};
    static const uint8_t expected[] = {0x11U, 0x22U, 0x33U, 0x33U};

    SetUpAndInit();
    CHECK(Uart_Write(UART_CHANNEL_0, data, 3U) == UART_TRUE);
    CHECK((s_uart[0].sentCount == 0U) && (s_uart[0].interrupts == (RX_INTERRUPTS | TX_INTERRUPT)));
    BecomeEmpty(UART_CHANNEL_0);
    CHECK(s_uart[0].sentCount == 1U);

    /* The next bytes follow the ones that still wait, and the array can be used again */
    CHECK(Uart_Write(UART_CHANNEL_0, &data[2], 1U) == UART_TRUE);
    memset(data, 0, sizeof(data));
    BecomeEmpty(UART_CHANNEL_0);
    BecomeEmpty(UART_CHANNEL_0);
    BecomeEmpty(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == 4U) && (memcmp(s_uart[0].sent, expected, 4U) == 0));

    /* Nothing left: the interrupt is switched off, a new byte switches it on again */
    CHECK(s_uart[0].interrupts == (RX_INTERRUPTS | TX_INTERRUPT));
    BecomeEmpty(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == 4U) && (s_uart[0].interrupts == RX_INTERRUPTS));
    BecomeEmpty(UART_CHANNEL_0);
    CHECK(s_uart[0].sentCount == 4U);
    CHECK(Uart_Write(UART_CHANNEL_0, expected, 1U) == UART_TRUE);
    BecomeEmpty(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == 5U) && (s_uart[0].sent[4] == 0x11U));
    CHECK((s_uart[1].sentCount == 0U) && (s_uart[1].interrupts == RX_INTERRUPTS));
}

static void Write_TakesAllOrNothing(void)
{
    static uint8_t data[UART_TX_BUFFER_SIZE + 1U];
    size_t i;

    SetUpAndInit();
    for (i = 0U; i < COUNT_OF(data); i++)
    {
        data[i] = (uint8_t)((i * 7U) + (i >> 8U));
    }

    CHECK(Uart_Write(UART_CHANNEL_1, data, UART_TX_BUFFER_SIZE + 1U) == UART_FALSE);
    CHECK(Uart_Write(UART_CHANNEL_1, NULL, 1U) == UART_FALSE);
    CHECK(s_uart[1].interrupts == RX_INTERRUPTS);
    CHECK(Uart_Write(UART_CHANNEL_1, data, UART_TX_BUFFER_SIZE) == UART_TRUE);
    CHECK(Uart_Write(UART_CHANNEL_1, data, 1U) == UART_FALSE);
    CHECK(Uart_Write(UART_CHANNEL_1, data, 0U) == UART_TRUE);
    BecomeEmpty(UART_CHANNEL_1);
    CHECK(Uart_Write(UART_CHANNEL_1, data, 2U) == UART_FALSE);
    CHECK(Uart_Write(UART_CHANNEL_1, &data[UART_TX_BUFFER_SIZE], 1U) == UART_TRUE);

    for (i = 0U; i < (UART_TX_BUFFER_SIZE + 5U); i++)
    {
        BecomeEmpty(UART_CHANNEL_1);
    }
    CHECK((s_uart[1].sentCount == sizeof(data)) && (memcmp(s_uart[1].sent, data, sizeof(data)) == 0));
}

/* ---------------------------------------------------------- Receive */

static void Receive_KeepsTheOrder(void)
{
    uint32_t i;

    SetUpAndInit();
    for (i = 0U; i < 256U; i++)
    {
        Arrive(UART_CHANNEL_0, i);
        Arrive(UART_CHANNEL_1, 255U - i);
    }
    for (i = 0U; i < 256U; i++)
    {
        CHECK(IsNextByte(UART_CHANNEL_0, (uint8_t)i));
        CHECK(IsNextByte(UART_CHANNEL_1, (uint8_t)(255U - i)));
    }
    CHECK(IsNothingWaiting(UART_CHANNEL_0) && IsNothingWaiting(UART_CHANNEL_1));
}

static void Receive_ReportsDamagedByteAtItsPlace(void)
{
    static const uint32_t errors[] = {LPUART_DATA_NOISY_MASK, LPUART_DATA_PARITYE_MASK, LPUART_DATA_FRETSC_MASK};
    size_t i;

    SetUpAndInit();
    for (i = 0U; i < COUNT_OF(errors); i++)
    {
        Arrive(UART_CHANNEL_0, 0x41U);
        Arrive(UART_CHANNEL_0, 0x42U | errors[i]);
        Arrive(UART_CHANNEL_0, 0x43U);
    }
    for (i = 0U; i < COUNT_OF(errors); i++)
    {
        CHECK(IsNextByte(UART_CHANNEL_0, 0x41U));
        CHECK(IsNextError(UART_CHANNEL_0));
        CHECK(IsNextByte(UART_CHANNEL_0, 0x43U));
    }
    CHECK(IsNothingWaiting(UART_CHANNEL_0) && IsNothingWaiting(UART_CHANNEL_1));
}

static void Receive_ReportsOverrunAfterTheBytesBefore(void)
{
    SetUpAndInit();
    s_uart[0].flags = (uint32_t)kLPUART_RxOverrunFlag;
    Arrive(UART_CHANNEL_0, 0x01U);
    CHECK((s_uart[0].flags & (uint32_t)kLPUART_RxOverrunFlag) != 0U);
    Arrive(UART_CHANNEL_0, 0x02U);
    CHECK((s_uart[0].flags & (uint32_t)kLPUART_RxOverrunFlag) != 0U);
    RunInterrupt(UART_CHANNEL_0);
    CHECK((s_uart[0].flags & (uint32_t)kLPUART_RxOverrunFlag) == 0U);
    Arrive(UART_CHANNEL_0, 0x03U);

    CHECK(IsNextByte(UART_CHANNEL_0, 0x01U));
    CHECK(IsNextByte(UART_CHANNEL_0, 0x02U));
    CHECK(IsNextError(UART_CHANNEL_0));
    CHECK(IsNextByte(UART_CHANNEL_0, 0x03U));
    CHECK(IsNothingWaiting(UART_CHANNEL_0));
}

static void Receive_ReportsLossWhenTheBufferIsFull(void)
{
    uint32_t i;

    SetUpAndInit();
    for (i = 0U; i < (UART_RX_BUFFER_SIZE + 10U); i++)
    {
        Arrive(UART_CHANNEL_0, i & 0xFFU);
    }
    CHECK(IsNextByte(UART_CHANNEL_0, 0U));
    CHECK(IsNextByte(UART_CHANNEL_0, 1U));
    Arrive(UART_CHANNEL_0, 0xA5U);
    for (i = 2U; i < (UART_RX_BUFFER_SIZE - 1U); i++)
    {
        CHECK(IsNextByte(UART_CHANNEL_0, (uint8_t)i));
    }
    CHECK(IsNextError(UART_CHANNEL_0));
    CHECK(IsNextByte(UART_CHANNEL_0, 0xA5U));
    CHECK(IsNothingWaiting(UART_CHANNEL_0));
}

static void Interrupt_HandlesOneByteInEachDirection(void)
{
    static const uint8_t data[] = {0x0AU, 0x0BU};

    SetUpAndInit();
    CHECK(Uart_Write(UART_CHANNEL_0, data, 2U) == UART_TRUE);
    s_uart[0].flags = (uint32_t)kLPUART_RxDataRegFullFlag | (uint32_t)kLPUART_TxDataRegEmptyFlag;
    g_lpuart[0].DATA = 0x77U;
    RunInterrupt(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == 1U) && (s_uart[0].sent[0] == 0x0AU));
    CHECK(IsNextByte(UART_CHANNEL_0, 0x77U) && IsNothingWaiting(UART_CHANNEL_0));

    /* Nothing to do */
    s_uart[0].flags = 0U;
    RunInterrupt(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == 1U) && IsNothingWaiting(UART_CHANNEL_0));
}

static void Counters_CanWrapAround(void)
{
    static uint8_t data[UART_TX_BUFFER_SIZE];
    size_t i;

    SetUpAndInit();
    SetCounter(&s_channel[0].rxWritten, UINT32_MAX - 5U);
    SetCounter(&s_channel[0].rxRead, UINT32_MAX - 5U);
    SetCounter(&s_channel[0].txWritten, UINT32_MAX - 5U);
    SetCounter(&s_channel[0].txRead, UINT32_MAX - 5U);

    for (i = 0U; i < COUNT_OF(data); i++)
    {
        data[i] = (uint8_t)(i ^ (i >> 8U));
        Arrive(UART_CHANNEL_0, data[i]);
    }
    CHECK(Uart_Write(UART_CHANNEL_0, data, UART_TX_BUFFER_SIZE) == UART_TRUE);
    CHECK(Uart_Write(UART_CHANNEL_0, data, 1U) == UART_FALSE);
    for (i = 0U; i < (UART_RX_BUFFER_SIZE - 1U); i++)
    {
        CHECK(IsNextByte(UART_CHANNEL_0, data[i]));
        BecomeEmpty(UART_CHANNEL_0);
    }
    CHECK(IsNextError(UART_CHANNEL_0) && IsNothingWaiting(UART_CHANNEL_0));
    BecomeEmpty(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == sizeof(data)) && (memcmp(s_uart[0].sent, data, sizeof(data)) == 0));
}

/* ---------------------------------------------------------- Single bit errors (SEU) */

/*
 * State in which the bits change: both buffers have been filled once completely with the byte OLD_BYTE, then the bytes
 * 1 to WAITING arrived and were written. The bytes WAITING + 1 to 2 * WAITING follow after the bit error.
 */
#define OLD_BYTE 0xEEU
#define WAITING  25U

static Channel_t s_start;

static void SetUpSeu(void)
{
    static uint8_t old[UART_TX_BUFFER_SIZE];
    uint8_t data;
    size_t i;

    SetUpAndInit();
    memset(old, (int)OLD_BYTE, sizeof(old));
    CHECK(Uart_Write(UART_CHANNEL_0, old, UART_TX_BUFFER_SIZE) == UART_TRUE);
    for (i = 0U; i < UART_TX_BUFFER_SIZE; i++)
    {
        BecomeEmpty(UART_CHANNEL_0);
        Arrive(UART_CHANNEL_0, OLD_BYTE);
        CHECK(IsNextByte(UART_CHANNEL_0, OLD_BYTE));
    }
    for (data = 1U; data <= WAITING; data++)
    {
        Arrive(UART_CHANNEL_0, data);
        CHECK(Uart_Write(UART_CHANNEL_0, &data, 1U) == UART_TRUE);
    }
    s_start = s_channel[0];
}

/* Goes back to the state of SetUpSeu(), changes one bit, and lets the next bytes arrive and be written */
static void ContinueWithWrongBit(size_t bit)
{
    uint8_t data;

    s_channel[0] = s_start;
    s_uart[0].sentCount = 0U;
    ((uint8_t *)&s_channel[0])[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
    for (data = WAITING + 1U; data <= (2U * WAITING); data++)
    {
        Arrive(UART_CHANNEL_0, data);
        CHECK(Uart_Write(UART_CHANNEL_0, &data, 1U) == UART_TRUE);
    }
}

/* All bytes are received and sent once and in the right order. damaged is the only one that may differ, 0 for none. */
static void CheckBytes(uint8_t damaged)
{
    uint8_t data;

    for (data = 1U; data <= (2U * WAITING); data++)
    {
        CHECK(IsNextByte(UART_CHANNEL_0, data) || (data == damaged));
        BecomeEmpty(UART_CHANNEL_0);
        CHECK((s_uart[0].sentCount == data) && ((s_uart[0].sent[data - 1U] == data) || (data == damaged)));
    }
    CHECK(IsNothingWaiting(UART_CHANNEL_0));
    BecomeEmpty(UART_CHANNEL_0);
    CHECK((s_uart[0].sentCount == (2U * WAITING)) && (s_uart[0].interrupts == RX_INTERRUPTS));
}

static void Seu_CountersAndReadyFlag(void)
{
    size_t bit;

    /* No byte is lost, damaged or repeated */
    SetUpSeu();
    for (bit = 0U; bit < (8U * offsetof(Channel_t, rxEvents)); bit++)
    {
        ContinueWithWrongBit(bit);
        CheckBytes(0U);
        CHECK(memcmp(&s_channel[0], &s_start, offsetof(Channel_t, rxWritten)) == 0);     /* The flag is repaired */
    }

    /* A wrong bit in the flag of a channel that is not ready does not switch it on */
    for (bit = 0U; bit < (8U * offsetof(Channel_t, rxWritten)); bit++)
    {
        SetUp();
        CHECK(Uart_Init(UART_CHANNEL_0, 0U) == UART_FALSE);
        ((uint8_t *)&s_channel[0])[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
        CHECK(Uart_ReadAndClearError(UART_CHANNEL_0) == UART_TRUE);
        CHECK(Uart_IsByteWaiting(UART_CHANNEL_0) == UART_FALSE);
    }
}

static void Seu_CounterThatIsBeingChanged(void)
{
    /* The interrupt can come between the three writes of the other side. Both values are right then. */
    static const uint32_t steps[][3] = {{8U, 7U, 7U}, {8U, 8U, 7U}, {8U, 8U, 8U}};
    static const uint32_t expected[] = {7U, 8U, 8U};
    Counter_t counter;
    size_t i;

    for (i = 0U; i < COUNT_OF(steps); i++)
    {
        counter.copy1 = steps[i][0];
        counter.copy2 = steps[i][1];
        counter.copy3 = steps[i][2];
        CHECK(GetCounter(&counter) == expected[i]);
    }
}

static void Seu_ReceivedEvents(void)
{
    const size_t first = 8U * offsetof(Channel_t, rxEvents);
    uint8_t damaged;
    size_t bit;

    /* Only the byte with the wrong bit is affected: it is another byte, or an error is reported for it */
    SetUpSeu();
    for (bit = 0U; bit < (16U * UART_RX_BUFFER_SIZE); bit++)
    {
        ContinueWithWrongBit(first + bit);
        damaged = (uint8_t)(((bit / 16U) < WAITING) ? ((bit / 16U) + 1U) : 0U);
        CheckBytes(damaged);
    }

    /* A wrong bit never turns an error into a byte */
    for (bit = 0U; bit < 16U; bit++)
    {
        SetUpAndInit();
        Arrive(UART_CHANNEL_0, LPUART_DATA_FRETSC_MASK);
        Arrive(UART_CHANNEL_0, 0x55U);
        ((uint8_t *)&s_channel[0].rxEvents[0])[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
        CHECK(IsNextError(UART_CHANNEL_0));
        CHECK(IsNextByte(UART_CHANNEL_0, 0x55U));
    }
}

static void Seu_BytesToSend(void)
{
    const size_t first = 8U * offsetof(Channel_t, txBytes);
    size_t bit;

    /* Only the byte with the wrong bit is affected */
    SetUpSeu();
    for (bit = 0U; bit < (8U * UART_TX_BUFFER_SIZE); bit++)
    {
        ContinueWithWrongBit(first + bit);
        CheckBytes((uint8_t)(((bit / 8U) < WAITING) ? ((bit / 8U) + 1U) : 0U));
    }
}

/* ---------------------------------------------------------- Test table */

typedef struct
{
    void (*run)(void);
    const char *name;
    const char *requirements;
} Test_t;

#define TEST(function, requirements) {function, #function, requirements}

static const Test_t TESTS[] =
{
    TEST(Init_StartsBothChannels, "UD-01"),
    TEST(Init_EmptiesTheBuffers, "UD-01"),
    TEST(Init_RejectsUnknownChannel, "UD-02"),
    TEST(Init_FailureSwitchesTheChannelOff, "UD-02, UD-03"),
    TEST(NotReady_DoesNotAccessTheHardware, "UD-03"),
    TEST(Write_SendsInTheBackground, "UD-04"),
    TEST(Write_TakesAllOrNothing, "UD-05"),
    TEST(Receive_KeepsTheOrder, "UD-06"),
    TEST(Receive_ReportsDamagedByteAtItsPlace, "UD-07, UD-10"),
    TEST(Receive_ReportsOverrunAfterTheBytesBefore, "UD-08, UD-10"),
    TEST(Receive_ReportsLossWhenTheBufferIsFull, "UD-09"),
    TEST(Interrupt_HandlesOneByteInEachDirection, "UD-11"),
    TEST(Counters_CanWrapAround, "UD-04, UD-05, UD-06, UD-09"),
    TEST(Seu_CountersAndReadyFlag, "UD-12, UD-13"),
    TEST(Seu_CounterThatIsBeingChanged, "UD-12"),
    TEST(Seu_ReceivedEvents, "UD-14"),
    TEST(Seu_BytesToSend, "UD-14")
};

int main(void)
{
    unsigned int failedTests = 0U;
    unsigned int before;
    size_t i;

    for (i = 0U; i < COUNT_OF(TESTS); i++)
    {
        before = s_failures;
        TESTS[i].run();
        printf("%s  %-46s %s\n", (s_failures == before) ? "PASS" : "FAIL", TESTS[i].name, TESTS[i].requirements);
        failedTests += (s_failures == before) ? 0U : 1U;
    }
    printf("\n%u tests, %u failed\n", (unsigned int)COUNT_OF(TESTS), failedTests);

    return (failedTests == 0U) ? 0 : 1;
}
