/**
 * @file  timing_test.c
 * @brief Measures on the board how long the functions of the serial port driver take. Not part of the product.
 *
 * Every function is measured with the cycle counter of the CPU (DWT CYCCNT) in
 * its worst case, with all interrupts switched off:
 *   - "cold": the instruction and data caches are empty,
 *   - "warm": the function has just been called.
 */
#include "timing_test.h"

#ifdef TIMING_TEST

#include "serial_port_config.h"
#include "uart_driver.h"

#include "fsl_device_registers.h"
#include "fsl_lpuart.h"

#include <stdbool.h>
#include <string.h>

#define TEST_BAUD_RATE     (1000000U)    /* Baud rate of the loopback */
#define RX_WAIT_MS         (4U)          /* Time in which more than SERIAL_PORT_READ_LIMIT bytes arrive */
#define FILL_SIZE          (200U)        /* Bytes sent to fill the receive buffer, more than SERIAL_PORT_READ_LIMIT */
#define REPEAT_COUNT       (20U)         /* Measurements of each function between two reports */
#define REPORT_WAIT_MS     (1000U)       /* Time between two reports */
#define DWT_UNLOCK_KEY     (0xC5ACCE55U) /* Opens the registers of the cycle counter */
#define NUMBER_DIGITS      (6U)          /* Digits of a number in a report */
#define SHORT_LENGTH       (1U)          /* Shortest data */

/* Every function that is measured */
typedef struct
{
    const char *name;     /* Text in the report */
    void (*prepare)(void); /* Creates the worst case, not measured */
    void (*run)(void);     /* Calls the function */
} testCase_t;

/* Result of a function in cycles. Can also be read with the debugger. */
typedef struct
{
    uint32_t cold; /* Longest time with empty caches */
    uint32_t warm; /* Longest time with filled caches */
} testResult_t;

void LPUART7_IRQHandler(void);

static void waitMs(uint32_t milliseconds);
static uint32_t measure(const testCase_t *testCase, bool isCold);
static void sendResult(const serialPort_t *reportPort, const char *name, const testResult_t *result);
static uint32_t appendText(uint8_t *text, uint32_t position, const char *addition);
static uint32_t appendNumber(uint8_t *text, uint32_t position, uint32_t number);
static void startUart(void);
static void fillWithPackets(uint16_t length);
static void prepareLongPackets(void);
static void prepareShortPackets(void);
static void prepareNoise(void);
static void prepareReadData(void);
static void prepareInterrupt(void);
static void runSend(void);
static void runReceive(void);
static void runGetFlags(void);
static void runReadData(void);
static void runInterrupt(void);
static void runPortInit(void);
static void runUartInit(void);

static uint8_t txBuffer[SERIAL_PORT_DATA_SIZE_MAX + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet to send */
static uint8_t rxBuffer[SERIAL_PORT_DATA_SIZE_MAX + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet being received */
static uint8_t rxData[SERIAL_PORT_DATA_SIZE_MAX];                               /* Data of the last packet */
static uint8_t testData[SERIAL_PORT_DATA_SIZE_MAX];                             /* Data to send, and data that was read */
static uint8_t noise[FILL_SIZE];                                                /* Bytes that are not a packet */

/* Replaces the settings of UART1. The headers are equal, so that the port receives its own packets. */
static const serialPortConfig_t testConfig =
{
    .id             = SERIAL_PORT_ID_UART1,
    .byteOrder      = SERIAL_PORT_MSB_FIRST,
    .txHeader       = {0x01U, 0x02U, 0x03U},
    .txBuffer       = txBuffer,
    .txBufferSize   = (uint32_t)sizeof(txBuffer),
    .rxHeader       = {0x01U, 0x02U, 0x03U},
    .rxLengthMin    = 1U,
    .rxLengthMax    = SERIAL_PORT_DATA_SIZE_MAX,
    .rxBuffer       = rxBuffer,
    .rxBufferSize   = (uint32_t)sizeof(rxBuffer),
    .rxData         = rxData,
    .rxDataSize     = (uint32_t)sizeof(rxData),
    .rxTimeoutCalls = 50U
};

static const testCase_t testCases[] =
{
    {"serialPortReceive, long packets", prepareLongPackets, runReceive},
    {"serialPortReceive, short packets", prepareShortPackets, runReceive},
    {"serialPortReceive, noise", prepareNoise, runReceive},
    {"serialPortSend", startUart, runSend},
    {"serialPortReadData", prepareReadData, runReadData},
    {"serialPortGetFlags", startUart, runGetFlags},
    {"UART interrupt", prepareInterrupt, runInterrupt},
    {"serialPortInit (no limit)", startUart, runPortInit},
    {"uartInit (no limit)", startUart, runUartInit}
};

#define TEST_CASE_COUNT (sizeof(testCases) / sizeof(testCases[0]))

static serialPort_t          testPort;                     /* Port on UART1 */
static volatile testResult_t testResults[TEST_CASE_COUNT]; /* Longest times since the start */

void timingTestRun(const serialPort_t *reportPort)
{
    testResult_t result; /* Longest times of a function */
    uint32_t     cycles; /* Time of one call */
    uint32_t     i;      /* Index of the function */
    uint32_t     repeat; /* Number of the measurement */

    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->LAR          = DWT_UNLOCK_KEY;
    DWT->CYCCNT       = 0U;
    DWT->CTRL        |= DWT_CTRL_CYCCNTENA_Msk;

    startUart();

    for (;;)
    {
        for (i = 0U; i < TEST_CASE_COUNT; i++)
        {
            result.cold = testResults[i].cold;
            result.warm = testResults[i].warm;

            for (repeat = 0U; repeat < REPEAT_COUNT; repeat++)
            {
                cycles      = measure(&testCases[i], true);
                result.cold = (cycles > result.cold) ? cycles : result.cold;
                cycles      = measure(&testCases[i], false);
                result.warm = (cycles > result.warm) ? cycles : result.warm;
            }

            testResults[i].cold = result.cold;
            testResults[i].warm = result.warm;
            sendResult(reportPort, testCases[i].name, &result);
        }

        waitMs(REPORT_WAIT_MS);
    }
}

/**
 * @brief Waits.
 * @param[in] milliseconds  Time to wait @range 0 .. 4000
 */
static void waitMs(uint32_t milliseconds)
{
    const uint32_t start = DWT->CYCCNT; /* Cycle counter at the start */

    while ((DWT->CYCCNT - start) < (milliseconds * (SystemCoreClock / 1000U)))
    {
        /* Wait */
    }
}

/**
 * @brief Measures one call.
 * @param[in] testCase  Function to measure @range not NULL
 * @param[in] isCold    true: with empty caches
 * @return Time in cycles, including about 10 cycles for the measurement itself
 */
static uint32_t measure(const testCase_t *testCase, bool isCold)
{
    uint32_t interruptState; /* Interrupts before the measurement */
    uint32_t start;          /* Cycle counter at the start */
    uint32_t cycles;         /* Return value */

    if (!isCold)
    {
        /* Fills the caches */
        testCase->prepare();
        testCase->run();
    }

    testCase->prepare();
    interruptState = DisableGlobalIRQ();

    if (isCold)
    {
        SCB_CleanInvalidateDCache();
        SCB_InvalidateICache();
    }

    start = DWT->CYCCNT;
    testCase->run();
    __DSB();
    cycles = DWT->CYCCNT - start;
    EnableGlobalIRQ(interruptState);

    return cycles;
}

/**
 * @brief Sends a packet with the text "name: cold / warm cycles".
 * @param[in] reportPort  Initialized port
 * @param[in] name        Name of the function @range not NULL
 * @param[in] result      Times of the function @range not NULL
 */
static void sendResult(const serialPort_t *reportPort, const char *name, const testResult_t *result)
{
    uint8_t  text[SERIAL_PORT_UART0_TX_DATA_SIZE]; /* Text of the packet */
    uint32_t length;                               /* Number of characters */

    length = appendText(text, 0U, name);
    length = appendText(text, length, ": ");
    length = appendNumber(text, length, result->cold);
    length = appendText(text, length, " / ");
    length = appendNumber(text, length, result->warm);
    length = appendText(text, length, " cycles");

    (void)serialPortSend(reportPort, text, (uint16_t)length);
}

/**
 * @brief Appends a text.
 * @param[out] text      Memory of the text @range not NULL
 * @param[in]  position  Number of characters so far
 * @param[in]  addition  Text to append @range not NULL
 * @return Number of characters
 */
static uint32_t appendText(uint8_t *text, uint32_t position, const char *addition)
{
    const uint32_t length = strlen(addition); /* Number of characters to append */

    (void)memcpy(&text[position], (const uint8_t *)addition, length);

    return position + length;
}

/**
 * @brief Appends the last six digits of a number.
 * @param[out] text      Memory of the text @range not NULL
 * @param[in]  position  Number of characters so far
 * @param[in]  number    Number to append
 * @return Number of characters
 */
static uint32_t appendNumber(uint8_t *text, uint32_t position, uint32_t number)
{
    uint32_t rest = number; /* Digits that are not written yet */
    uint32_t i;             /* Number of the digit, from the right */

    for (i = 1U; i <= NUMBER_DIGITS; i++)
    {
        text[(position + NUMBER_DIGITS) - i] = (uint8_t)((uint32_t)'0' + (rest % 10U));
        rest /= 10U;
    }

    return position + NUMBER_DIGITS;
}

/**
 * @brief Starts UART1 again with empty buffers so that it receives what it sends, and prepares the port for it.
 */
static void startUart(void)
{
    uint32_t control; /* Settings of the UART */

    (void)uartInit(UART_CHANNEL_1, TEST_BAUD_RATE);
    control       = LPUART7->CTRL;
    LPUART7->CTRL = control & ~(LPUART_CTRL_TE_MASK | LPUART_CTRL_RE_MASK); /* LOOPS must not change while they are on */
    LPUART7->CTRL = control | LPUART_CTRL_LOOPS_MASK;
    (void)serialPortInit(&testPort, &testConfig);
}

/**
 * @brief Sends packets until more than SERIAL_PORT_READ_LIMIT bytes are waiting.
 * @param[in] length  Data bytes in a packet @range 1 .. SERIAL_PORT_DATA_SIZE_MAX
 */
static void fillWithPackets(uint16_t length)
{
    uint32_t sent = 0U; /* Number of bytes */

    startUart();

    while (sent < FILL_SIZE)
    {
        (void)serialPortSend(&testPort, testData, length);
        sent += (uint32_t)length + SERIAL_PORT_OVERHEAD_SIZE;
    }

    waitMs(RX_WAIT_MS);
}

/**
 * @brief Worst case: the longest packets.
 */
static void prepareLongPackets(void)
{
    fillWithPackets(SERIAL_PORT_DATA_SIZE_MAX);
}

/**
 * @brief Worst case: as many packets as possible.
 */
static void prepareShortPackets(void)
{
    fillWithPackets(SHORT_LENGTH);
}

/**
 * @brief Worst case: no header is found.
 */
static void prepareNoise(void)
{
    (void)memset(noise, 0x01, sizeof(noise));
    startUart();
    (void)uartWrite(UART_CHANNEL_1, noise, FILL_SIZE);
    waitMs(RX_WAIT_MS);
}

/**
 * @brief Receives one packet with the longest data.
 */
static void prepareReadData(void)
{
    startUart();
    (void)serialPortSend(&testPort, testData, SERIAL_PORT_DATA_SIZE_MAX);
    waitMs(RX_WAIT_MS);
    (void)serialPortReceive(&testPort);
}

/**
 * @brief One byte has been received, and the next one can be sent.
 */
static void prepareInterrupt(void)
{
    startUart();
    (void)DisableIRQ(LPUART7_IRQn);
    (void)uartWrite(UART_CHANNEL_1, testData, 2U);
    LPUART7_IRQHandler(); /* Sends the first byte */
    waitMs(1U);
}

/**
 * @brief Calls serialPortReceive().
 */
static void runReceive(void)
{
    (void)serialPortReceive(&testPort);
}

/**
 * @brief Calls serialPortSend() with the longest data.
 */
static void runSend(void)
{
    (void)serialPortSend(&testPort, testData, SERIAL_PORT_DATA_SIZE_MAX);
}

/**
 * @brief Calls serialPortReadData().
 */
static void runReadData(void)
{
    uint16_t length; /* Number of data bytes */

    (void)serialPortReadData(&testPort, testData, (uint32_t)sizeof(testData), &length);
}

/**
 * @brief Calls serialPortGetFlags().
 */
static void runGetFlags(void)
{
    serialPortFlags_t flags; /* Flags of the port */

    (void)serialPortGetFlags(&testPort, &flags);
}

/**
 * @brief Calls the interrupt function.
 */
static void runInterrupt(void)
{
    LPUART7_IRQHandler();
}

/**
 * @brief Calls serialPortInit().
 */
static void runPortInit(void)
{
    (void)serialPortInit(&testPort, &testConfig);
}

/**
 * @brief Calls uartInit().
 */
static void runUartInit(void)
{
    (void)uartInit(UART_CHANNEL_1, TEST_BAUD_RATE);
}

#endif /* TIMING_TEST */
