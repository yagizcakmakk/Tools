/**
 * @file  test_serial_port.c
 * @brief Requirement based tests of serial_port.c and serial_port_config.c.
 *
 * The expected packets were calculated with another CRC-32 implementation
 * (zlib), not with the code under test. The Seu tests change single bits in the
 * memory of the driver. The numbers in the test table are the requirements in
 * docs/design_description.md.
 */
#include "serial_port.h"
#include "serial_port_config.h"
#include "uart_driver_sim.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

#define COUNT_OF(array) (sizeof(array) / sizeof((array)[0]))
#define CHECK(condition) check((condition), #condition, __LINE__)

#define TIMEOUT_CALLS 5U
#define LONGEST_DATA  8U
#define CANARY        0xEEU

/* 11 22 33 and 44 as packets, header AA 55 01, MSB first */
static const uint8_t packet3[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x03U, 0x11U, 0x22U, 0x33U, 0xF3U, 0x2DU, 0x70U, 0x07U};
static const uint8_t packet1[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x01U, 0x44U, 0x29U, 0xA0U, 0x00U, 0x3DU};
/* 11 22 33 as packet, header AA 55 01, LSB first */
static const uint8_t packet3Lsb[] = {0xAAU, 0x55U, 0x01U, 0x03U, 0x00U, 0x11U, 0x22U, 0x33U, 0x39U, 0xA5U, 0x38U, 0xA6U};
/* 44 as packet with a wrong bit in the CRC */
static const uint8_t wrongCrc[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x01U, 0x44U, 0x29U, 0xA0U, 0x00U, 0x3CU};
static const uint8_t data3[] = {0x11U, 0x22U, 0x33U};
static const uint8_t data1[] = {0x44U};

/* Buffers of the port under test, with one guard byte behind each of them */
static uint8_t testTxBuffer[32U + 1U];
static uint8_t testRxBuffer[LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE + 1U];
static uint8_t testRxData[LONGEST_DATA + 1U];

/* Memory for buffers whose position is important */
static uint8_t arena[300];

static serialPortConfig_t testConfig;
static serialPort_t        testPort;
static unsigned int        failures;

static void check(bool condition, const char *text, int line)
{
    if (!condition)
    {
        failures++;
        printf("    line %d: %s\n", line, text);
    }
}

/* Valid settings for 1 to 8 received data bytes on UART0 */
static void setUp(void)
{
    static const serialPortConfig_t config =
    {
        .id = SERIAL_PORT_ID_UART0,
        .byteOrder = SERIAL_PORT_MSB_FIRST,
        .txHeader = {0xAAU, 0x55U, 0x02U},
        .txBuffer = testTxBuffer,
        .txBufferSize = sizeof(testTxBuffer) - 1U,
        .rxHeader = {0xAAU, 0x55U, 0x01U},
        .rxLengthMin = 1U,
        .rxLengthMax = LONGEST_DATA,
        .rxBuffer = testRxBuffer,
        .rxBufferSize = sizeof(testRxBuffer) - 1U,
        .rxData = testRxData,
        .rxDataSize = sizeof(testRxData) - 1U,
        .rxTimeoutCalls = TIMEOUT_CALLS
    };

    uartSimReset();
    memset(testTxBuffer, (int)CANARY, sizeof(testTxBuffer));
    memset(testRxBuffer, (int)CANARY, sizeof(testRxBuffer));
    memset(testRxData, (int)CANARY, sizeof(testRxData));
    memset(&testPort, 0, sizeof(testPort));
    testConfig = config;
}

static void setUpAndInit(void)
{
    setUp();
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
}

static void checkGuards(void)
{
    CHECK(testTxBuffer[sizeof(testTxBuffer) - 1U] == CANARY);
    CHECK(testRxBuffer[sizeof(testRxBuffer) - 1U] == CANARY);
    CHECK(testRxData[sizeof(testRxData) - 1U] == CANARY);
}

/* All flags in one number: valid, comm, noise, length, crc, timeout, overrun, hardware, state */
#define VALID    0x100U
#define COMM     0x080U
#define NOISE    0x040U
#define LENGTH   0x020U
#define CRC      0x010U
#define TIMEOUT  0x008U
#define OVERRUN  0x004U
#define HARDWARE 0x002U
#define STATE    0x001U

static unsigned int bit(serialPortFlag_t flag, unsigned int bit)
{
    CHECK((flag == SERIAL_PORT_TRUE) || (flag == SERIAL_PORT_FALSE));
    return (flag == SERIAL_PORT_TRUE) ? bit : 0U;
}

static unsigned int flags(const serialPort_t *port)
{
    serialPortFlags_t copy;
    const serialPortFlags_t *f = &copy;

    CHECK(serialPortGetFlags(port, &copy) == SERIAL_PORT_OK);
    return bit(f->dataValid, VALID) | bit(f->commError, COMM) | bit(f->noiseError, NOISE) | bit(f->lengthError, LENGTH) |
           bit(f->crcError, CRC) | bit(f->timeoutError, TIMEOUT) | bit(f->overrunError, OVERRUN) |
           bit(f->hardwareError, HARDWARE) | bit(f->stateError, STATE);
}

/* Calls serialPortReceive() once and returns the flags */
static unsigned int receive(void)
{
    CHECK(serialPortReceive(&testPort) == SERIAL_PORT_OK);
    return flags(&testPort);
}

/* Lets bytes arrive, calls serialPortReceive() once and returns the flags */
static unsigned int receiveBytes(const uint8_t *data, size_t length)
{
    uartSimArrive(UART_CHANNEL_0, data, length);
    return receive();
}

#define RECEIVE(...) receiveBytes((const uint8_t[]){__VA_ARGS__}, sizeof((const uint8_t[]){__VA_ARGS__}))

/* Reads the data. It has to be the expected one, and a second attempt must not return it again. */
static bool portDataIs(serialPort_t *port, const uint8_t *data, uint16_t length)
{
    static uint8_t received[1000];
    uint16_t receivedLength = 0U;

    return (serialPortReadData(port, received, sizeof(received), &receivedLength) == SERIAL_PORT_OK) &&
           (receivedLength == length) && (memcmp(received, data, length) == 0) &&
           (serialPortReadData(port, received, sizeof(received), &receivedLength) == SERIAL_PORT_NO_DATA);
}

static bool dataIs(const uint8_t *data, uint16_t length)
{
    return portDataIs(&testPort, data, length);
}

/* Reads the data and returns the result. If there is no data, the destination must stay as it is. */
static serialPortStatus_t readStatus(void)
{
    uint8_t data[LONGEST_DATA];
    uint16_t length = 0xEEEEU;
    serialPortStatus_t status;
    size_t i;

    memset(data, (int)CANARY, sizeof(data));
    status = serialPortReadData(&testPort, data, sizeof(data), &length);
    CHECK((status == SERIAL_PORT_OK) || (length == 0xEEEEU));
    for (i = 0U; (status == SERIAL_PORT_NO_DATA) && (i < sizeof(data)); i++)
    {
        CHECK(data[i] == CANARY);
    }
    return status;
}

static void flipBit(void *memory, size_t bit)
{
    ((uint8_t *)memory)[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
}

/* ------------------------------------------------------------------- Init */

static void initAcceptsValidSettings(void)
{
    setUp();
    memset(&testPort, 0xFF, sizeof(testPort));      /* The object does not have to be cleared before */
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(flags(&testPort) == 0U);
    CHECK(readStatus() == SERIAL_PORT_NO_DATA);
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(dataIs(data3, 3U));
}

static void initAcceptsLimits(void)
{
    setUp();
    testConfig.id           = SERIAL_PORT_ID_COUNT - 1U;
    testConfig.txBufferSize = SERIAL_PORT_OVERHEAD_SIZE + 1U;
    testConfig.rxLengthMin  = LONGEST_DATA;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);

    /* The longest data that the driver accepts */
    testConfig.txBuffer     = arena;
    testConfig.txBufferSize = SERIAL_PORT_DATA_SIZE_MAX + SERIAL_PORT_OVERHEAD_SIZE;
    testConfig.rxLengthMax  = SERIAL_PORT_DATA_SIZE_MAX;
    testConfig.rxBuffer     = &arena[100];
    testConfig.rxBufferSize = SERIAL_PORT_DATA_SIZE_MAX + SERIAL_PORT_OVERHEAD_SIZE;
    testConfig.rxData       = &arena[200];
    testConfig.rxDataSize   = SERIAL_PORT_DATA_SIZE_MAX;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
}

static void initDiscardsUnfinishedPacket(void)
{
    setUpAndInit();
    CHECK(receiveBytes(packet3, 7U) == 0U);
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
}

static void initDiscardsUnreadData(void)
{
    setUpAndInit();
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(flags(&testPort) == 0U);
    CHECK(readStatus() == SERIAL_PORT_NO_DATA);
}

static void initRestartsTimeout(void)
{
    unsigned int call;

    setUpAndInit();
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(receive() == 0U);
    }
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(receive() == 0U);
    }
    CHECK(receive() == (COMM | TIMEOUT));
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(receive() == 0U);
}

static void initRejectsNullArguments(void)
{
    setUp();
    CHECK(serialPortInit(NULL, &testConfig) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(serialPortInit(&testPort, NULL) == SERIAL_PORT_ERROR_NULL_POINTER);
}

static void initRejectsNullBuffers(void)
{
    setUp();
    testConfig.txBuffer = NULL;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_NULL_POINTER);
    setUp();
    testConfig.rxBuffer = NULL;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_NULL_POINTER);
    setUp();
    testConfig.rxData = NULL;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_NULL_POINTER);
}

static void initRejectsUnknownId(void)
{
    setUp();
    testConfig.id = SERIAL_PORT_ID_COUNT;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_ID);
    testConfig.id = 0xFFU;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_ID);
}

/* Settings with 20 bytes txBuffer, 17 bytes rxBuffer and 8 bytes rxData at the given positions. Returns the result. */
static serialPortStatus_t initWithAreas(uint8_t *txBuffer, uint8_t *rxBuffer, uint8_t *rxData)
{
    setUp();
    testConfig.txBuffer     = txBuffer;
    testConfig.txBufferSize = 20U;
    testConfig.rxBuffer     = rxBuffer;
    testConfig.rxBufferSize = LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE;
    testConfig.rxData       = rxData;
    testConfig.rxDataSize   = LONGEST_DATA;
    return serialPortInit(&testPort, &testConfig);
}

static void initRejectsOverlappingBuffers(void)
{
    static const struct { size_t tx; size_t rx; size_t data; } wrong[] =
    {
        {0U, 0U, 100U}, {0U, 100U, 0U}, {100U, 0U, 0U},         /* Same address */
        {0U, 19U, 100U}, {16U, 0U, 100U},                       /* The last byte of one is the first byte of the other */
        {0U, 100U, 19U}, {7U, 100U, 0U},
        {100U, 0U, 16U}, {100U, 7U, 0U},
        {0U, 2U, 100U}, {0U, 100U, 5U}, {100U, 0U, 5U}          /* One is inside of the other */
    };
    size_t i;

    for (i = 0U; i < COUNT_OF(wrong); i++)
    {
        CHECK(initWithAreas(&arena[wrong[i].tx], &arena[wrong[i].rx], &arena[wrong[i].data]) ==
              SERIAL_PORT_ERROR_BUFFER_OVERLAP);
        CHECK(serialPortSend(&testPort, data3, 3U) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
        CHECK(serialPortReceive(&testPort) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    }
}

static void initAcceptsAdjacentBuffers(void)
{
    /* No byte between the buffers, in both orders */
    CHECK(initWithAreas(&arena[0], &arena[20], &arena[37]) == SERIAL_PORT_OK);
    CHECK(initWithAreas(&arena[25], &arena[8], &arena[0]) == SERIAL_PORT_OK);
}

static void initRejectsBufferInTheObject(void)
{
    static struct { uint8_t before[20]; serialPort_t port; uint8_t after[20]; } memory;
    uint8_t *object = (uint8_t *)&memory.port;

    /* Directly in front of the object and directly behind it */
    (void)initWithAreas(arena, &arena[100], &arena[200]);
    testConfig.txBuffer = object - 20;
    CHECK(serialPortInit(&memory.port, &testConfig) == SERIAL_PORT_OK);
    testConfig.txBuffer = object + sizeof(serialPort_t);
    CHECK(serialPortInit(&memory.port, &testConfig) == SERIAL_PORT_OK);

    /* One byte in common, and completely inside */
    testConfig.txBuffer = object - 19;
    CHECK(serialPortInit(&memory.port, &testConfig) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);
    testConfig.txBuffer = object + sizeof(serialPort_t) - 1U;
    CHECK(serialPortInit(&memory.port, &testConfig) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);
    testConfig.txBuffer = object + 4;
    CHECK(serialPortInit(&memory.port, &testConfig) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);
}

static void initRejectsBufferOfAnotherPort(void)
{
    const serialPortConfig_t *other = &serialPortConfigTable[SERIAL_PORT_ID_UART1];

    /* The settings have the ID of UART0 */
    CHECK(initWithAreas(arena, &arena[100], other->txBuffer) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);
    CHECK(initWithAreas(arena, other->rxBuffer + 24, &arena[200]) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);
    CHECK(initWithAreas(other->rxData + 15, &arena[100], &arena[200]) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);

    /* The buffers that the table has for the own ID can be used */
    CHECK(initWithAreas(serialPortConfigTable[SERIAL_PORT_ID_UART0].txBuffer, &arena[100], &arena[200]) == SERIAL_PORT_OK);
}

static void initRejectsAddressOverflow(void)
{
    /* The addresses are only compared, nothing is written to them */
    uint8_t *const last20 = (uint8_t *)(UINTPTR_MAX - 20U);

    CHECK(initWithAreas(last20, &arena[100], &arena[200]) == SERIAL_PORT_OK);
    CHECK(initWithAreas(last20 + 1, &arena[100], &arena[200]) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);
    CHECK(initWithAreas(arena, last20 + 10, &arena[200]) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);
    CHECK(initWithAreas(arena, &arena[100], last20 + 19) == SERIAL_PORT_ERROR_BUFFER_OVERLAP);
}

static void initRejectsUnknownByteOrder(void)
{
    setUp();
    testConfig.byteOrder = (serialPortByteOrder_t)2;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_BYTE_ORDER);
}

static void initRejectsWrongTxBufferSize(void)
{
    setUp();
    testConfig.txBufferSize = SERIAL_PORT_OVERHEAD_SIZE;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_TX_BUFFER_SIZE);
    testConfig.txBufferSize = 0U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_TX_BUFFER_SIZE);
    testConfig.txBufferSize = SERIAL_PORT_DATA_SIZE_MAX + SERIAL_PORT_OVERHEAD_SIZE + 1U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_TX_BUFFER_SIZE);
}

static void initRejectsWrongLengthRange(void)
{
    setUp();
    testConfig.rxLengthMin = 0U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_RX_LENGTH_RANGE);
    testConfig.rxLengthMin = LONGEST_DATA + 1U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_RX_LENGTH_RANGE);
}

static void initRejectsWrongRxBufferSize(void)
{
    setUp();
    testConfig.rxBufferSize = LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE - 1U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_RX_BUFFER_SIZE);

    /* The sum must not wrap around at 16 bits */
    testConfig.rxLengthMax = 0xFFFFU;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_RX_BUFFER_SIZE);

    testConfig.rxLengthMax  = LONGEST_DATA;
    testConfig.rxBufferSize = SERIAL_PORT_DATA_SIZE_MAX + SERIAL_PORT_OVERHEAD_SIZE + 1U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_RX_BUFFER_SIZE);
}

static void initRejectsSmallRxData(void)
{
    setUp();
    testConfig.rxDataSize = LONGEST_DATA - 1U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_RX_DATA_SIZE);

    /* rxData has to hold everything that fits into rxBuffer, even if the packets are shorter */
    testConfig.rxDataSize  = LONGEST_DATA - 1U;
    testConfig.rxLengthMax = LONGEST_DATA - 1U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_RX_DATA_SIZE);
}

static void initFailureDisablesObject(void)
{
    setUp();
    CHECK(serialPortSend(&testPort, data3, 3U) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(serialPortReceive(&testPort) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(flags(&testPort) == (COMM | STATE));
    CHECK(readStatus() == SERIAL_PORT_ERROR_NOT_INITIALIZED);

    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    testConfig.rxDataSize = 0U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_ERROR_RX_DATA_SIZE);
    uartSimArrive(UART_CHANNEL_0, packet3, sizeof(packet3));
    CHECK(serialPortSend(&testPort, data3, 3U) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(serialPortReceive(&testPort) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(flags(&testPort) == (COMM | STATE));
    CHECK(readStatus() == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(uartSimWriteCount(UART_CHANNEL_0) == 0U);
    CHECK(uartSimWaiting(UART_CHANNEL_0) == sizeof(packet3));
}

/* ------------------------------------------------------------------- Send */

static void sendBuildsPacketMsbFirst(void)
{
    static const uint8_t expected[] = {0xAAU, 0x55U, 0x02U, 0x00U, 0x03U, 0x11U, 0x22U, 0x33U, 0x75U, 0xB9U, 0x02U, 0xA9U};
    const uint8_t *sent;
    size_t length;

    setUpAndInit();
    CHECK(serialPortSend(&testPort, data3, 3U) == SERIAL_PORT_OK);
    sent = uartSimLastWrite(UART_CHANNEL_0, &length);
    CHECK(uartSimWriteCount(UART_CHANNEL_0) == 1U);
    CHECK(length == sizeof(expected));
    CHECK(memcmp(sent, expected, sizeof(expected)) == 0);
    CHECK(memcmp(testTxBuffer, expected, sizeof(expected)) == 0);
    CHECK(testTxBuffer[sizeof(expected)] == CANARY);
}

static void sendBuildsPacketLsbFirst(void)
{
    static const uint8_t expected[] = {0xAAU, 0x55U, 0x02U, 0x03U, 0x00U, 0x11U, 0x22U, 0x33U, 0x97U, 0xD7U, 0xACU, 0x20U};
    const uint8_t *sent;
    size_t length;

    setUp();
    testConfig.byteOrder = SERIAL_PORT_LSB_FIRST;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(serialPortSend(&testPort, data3, 3U) == SERIAL_PORT_OK);
    sent = uartSimLastWrite(UART_CHANNEL_0, &length);
    CHECK((length == sizeof(expected)) && (memcmp(sent, expected, sizeof(expected)) == 0));
}

static void sendRejectsNullArguments(void)
{
    setUpAndInit();
    CHECK(serialPortSend(NULL, data3, 3U) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(serialPortSend(&testPort, NULL, 3U) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(uartSimWriteCount(UART_CHANNEL_0) == 0U);
}

static void sendChecksLength(void)
{
    static const uint8_t data[64] = {0U};
    const uint16_t longest = 32U - SERIAL_PORT_OVERHEAD_SIZE;
    size_t length;

    setUpAndInit();
    CHECK(serialPortSend(&testPort, data, 0U) == SERIAL_PORT_ERROR_TX_LENGTH);
    CHECK(serialPortSend(&testPort, data, longest + 1U) == SERIAL_PORT_ERROR_TX_LENGTH);
    CHECK(serialPortSend(&testPort, data, 0xFFFFU) == SERIAL_PORT_ERROR_TX_LENGTH);
    CHECK(uartSimWriteCount(UART_CHANNEL_0) == 0U);
    checkGuards();

    CHECK(serialPortSend(&testPort, data, 1U) == SERIAL_PORT_OK);
    CHECK(serialPortSend(&testPort, data, longest) == SERIAL_PORT_OK);
    (void)uartSimLastWrite(UART_CHANNEL_0, &length);
    CHECK(length == 32U);
    checkGuards();
}

static void sendReportsHardwareError(void)
{
    setUpAndInit();
    uartSimSetWriteResult(UART_FALSE);
    CHECK(serialPortSend(&testPort, data3, 3U) == SERIAL_PORT_ERROR_TX_HARDWARE);
    uartSimSetWriteResult(UART_TRUE);
    CHECK(serialPortSend(&testPort, data3, 3U) == SERIAL_PORT_OK);
}

/* ---------------------------------------------------------------- Receive */

static void receiveDeliversPacketMsbFirst(void)
{
    setUpAndInit();
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(dataIs(data3, 3U));
    CHECK(testRxData[3] == CANARY);
}

static void receiveDeliversPacketLsbFirst(void)
{
    setUp();
    testConfig.byteOrder = SERIAL_PORT_LSB_FIRST;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(receiveBytes(packet3Lsb, sizeof(packet3Lsb)) == VALID);
    CHECK(dataIs(data3, 3U));
}

static void receiveAcceptsPacketInPieces(void)
{
    /* Values of the state for header, length, data and CRC, and the field that is expected after each byte of packet3 */
    enum { HEADER_STATE = 0x55AA, LENGTH_STATE = 0xAA55, DATA_STATE = 0x5AA5, CRC_STATE = 0xA55A };
    static const uint32_t next[] = {HEADER_STATE, HEADER_STATE, LENGTH_STATE, LENGTH_STATE, DATA_STATE, DATA_STATE, DATA_STATE,
                                    CRC_STATE, CRC_STATE, CRC_STATE, CRC_STATE, HEADER_STATE};
    unsigned int packet;
    size_t i;

    setUp();
    testConfig.rxTimeoutCalls = 0U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    for (packet = 0U; packet < 2U; packet++)
    {
        for (i = 0U; i < (sizeof(packet3) - 1U); i++)
        {
            CHECK(receiveBytes(&packet3[i], 1U) == 0U);
            CHECK(testPort.rxState == next[i]);
            CHECK(readStatus() == SERIAL_PORT_NO_DATA);     /* Nothing is delivered before the CRC is checked */
        }
        CHECK(receiveBytes(&packet3[i], 1U) == VALID);
        CHECK(testPort.rxState == next[i]);
        CHECK(dataIs(data3, 3U));
    }
}

static void receiveClearsFlagsOfLastCall(void)
{
    setUpAndInit();
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(receive() == 0U);
    CHECK(RECEIVE(0x00U, 0x00U, 0x00U) == (COMM | NOISE));
    CHECK(receive() == 0U);
}

static void receiveKeepsLastOfSeveralPackets(void)
{
    setUpAndInit();
    uartSimArrive(UART_CHANNEL_0, packet1, sizeof(packet1));
    CHECK(receiveBytes(packet3, sizeof(packet3)) == (VALID | COMM | OVERRUN));
    CHECK(uartSimWaiting(UART_CHANNEL_0) == 0U);
    CHECK(dataIs(data3, 3U));
    CHECK(receive() == 0U);

    uartSimArrive(UART_CHANNEL_0, packet1, sizeof(packet1));
    uartSimArrive(UART_CHANNEL_0, packet3, sizeof(packet3));
    CHECK(receiveBytes(packet1, sizeof(packet1)) == (VALID | COMM | OVERRUN));
    CHECK(dataIs(data1, 1U));

    /* One packet per call is not an overrun, whether it is read or not */
    CHECK(receiveBytes(packet1, sizeof(packet1)) == VALID);
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(dataIs(data3, 3U));
}

static void receiveKeepsLastValidPacketNextToDamagedOnes(void)
{
    /* The damaged packet is the last one: the packet before it is delivered, there is only one valid packet */
    setUpAndInit();
    uartSimArrive(UART_CHANNEL_0, packet3, sizeof(packet3));
    CHECK(receiveBytes(wrongCrc, sizeof(wrongCrc)) == (VALID | COMM | CRC));
    CHECK(dataIs(data3, 3U));

    /* The damaged packet is between two valid ones */
    uartSimArrive(UART_CHANNEL_0, packet1, sizeof(packet1));
    uartSimArrive(UART_CHANNEL_0, wrongCrc, sizeof(wrongCrc));
    CHECK(receiveBytes(packet3, sizeof(packet3)) == (VALID | COMM | CRC | OVERRUN));
    CHECK(dataIs(data3, 3U));

    /* The second packet is not complete yet */
    uartSimArrive(UART_CHANNEL_0, packet1, sizeof(packet1));
    CHECK(receiveBytes(packet3, sizeof(packet3) - 1U) == VALID);
    CHECK(dataIs(data1, 1U));
    CHECK(receiveBytes(&packet3[sizeof(packet3) - 1U], 1U) == VALID);
    CHECK(dataIs(data3, 3U));
}

static void receiveLimitsBytesPerCall(void)
{
    static const uint8_t noise[SERIAL_PORT_READ_LIMIT + 10U] = {0U};

    /* One byte less than the limit: the call sees that no byte is left */
    setUpAndInit();
    CHECK(receiveBytes(noise, SERIAL_PORT_READ_LIMIT - 1U) == (COMM | NOISE));
    CHECK(uartSimWaiting(UART_CHANNEL_0) == 0U);

    /* The limit is reached: something newer can still be waiting */
    CHECK(receiveBytes(noise, SERIAL_PORT_READ_LIMIT) == (COMM | NOISE | OVERRUN));
    CHECK(receiveBytes(noise, sizeof(noise)) == (COMM | NOISE | OVERRUN));
    CHECK(uartSimWaiting(UART_CHANNEL_0) == 10U);
    CHECK(receive() == (COMM | NOISE));
    CHECK(uartSimWaiting(UART_CHANNEL_0) == 0U);
}

static void receiveContinuesInTheNextCall(void)
{
    /* The limit cuts the last packet at every position. It is not lost: the next call delivers it. */
    static const uint8_t noise[SERIAL_PORT_READ_LIMIT] = {0U};
    size_t position;

    for (position = 1U; position < sizeof(packet3); position++)
    {
        setUpAndInit();
        uartSimArrive(UART_CHANNEL_0, noise, SERIAL_PORT_READ_LIMIT - sizeof(packet1) - position);
        uartSimArrive(UART_CHANNEL_0, packet1, sizeof(packet1));
        CHECK(receiveBytes(packet3, sizeof(packet3)) == (VALID | COMM | NOISE | OVERRUN));
        CHECK(dataIs(data1, 1U));
        CHECK(receive() == VALID);
        CHECK(dataIs(data3, 3U));
    }
}

static void receiveAcceptsLengthLimits(void)
{
    /* 1 and 8 data bytes */
    static const uint8_t longest[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x08U, 0x01U, 0x02U, 0x03U, 0x04U,
                                      0x05U, 0x06U, 0x07U, 0x08U, 0xA2U, 0x59U, 0x49U, 0x2EU};

    setUpAndInit();
    CHECK(receiveBytes(packet1, sizeof(packet1)) == VALID);
    CHECK(dataIs(data1, 1U));
    CHECK(receiveBytes(longest, sizeof(longest)) == VALID);
    CHECK(dataIs(&longest[5], 8U));
    checkGuards();
}

static void receiveReportsWrongLength(void)
{
    setUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x00U) == (COMM | LENGTH));
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x09U) == (COMM | LENGTH));
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0xFFU, 0xFFU) == (COMM | LENGTH));
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x03U, 0x00U) == (COMM | LENGTH));   /* Wrong byte order */
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x01U, 0x03U) == (COMM | LENGTH));   /* 259: both bytes count */
}

static void receiveReportsWrongLengthOfFixedSizePacket(void)
{
    setUp();
    testConfig.rxLengthMin = 3U;
    testConfig.rxLengthMax = 3U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x02U) == (COMM | LENGTH));
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x04U) == (COMM | LENGTH));
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
}

static void receiveReportsNoise(void)
{
    setUpAndInit();

    /* One wrong byte at each position of the header */
    CHECK(RECEIVE(0xABU, 0x55U, 0x01U) == (COMM | NOISE));
    setUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x54U, 0x01U) == (COMM | NOISE));
    setUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x55U, 0x00U) == (COMM | NOISE));

    /* Less than three bytes can still become a header */
    setUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x55U) == 0U);
}

static void receiveFindsPacketAfterNoise(void)
{
    static const uint8_t header[] = {0xAAU, 0x55U, 0xAAU, 0xAAU, 0x55U};
    static const uint8_t other[] = {0x55U, 0x01U, 0x00U, 0x55U, 0xFFU};
    uint8_t noise;
    size_t length;

    /* Every length of noise, also noise that looks like the start of a header */
    for (length = 1U; length <= sizeof(header); length++)
    {
        setUpAndInit();
        uartSimArrive(UART_CHANNEL_0, header, length);
        CHECK(receiveBytes(packet3, sizeof(packet3)) == (VALID | COMM | NOISE));
        setUpAndInit();
        uartSimArrive(UART_CHANNEL_0, other, length);
        CHECK(receiveBytes(packet3, sizeof(packet3)) == (VALID | COMM | NOISE));
        CHECK(dataIs(data3, 3U));
    }

    /* Every value of a single byte */
    noise = 0U;
    do
    {
        setUpAndInit();
        uartSimArrive(UART_CHANNEL_0, &noise, 1U);
        CHECK(receiveBytes(packet3, sizeof(packet3)) == (VALID | COMM | NOISE));
        noise++;
    } while (noise != 0U);
}

static void receiveFindsHeaderWithRepeatedBytes(void)
{
    static const uint8_t packet[] = {0xAAU, 0xAAU, 0x55U, 0x00U, 0x03U, 0x11U, 0x22U, 0x33U, 0xF6U, 0x04U, 0x70U, 0xD6U};

    setUp();
    testConfig.rxHeader[1] = 0xAAU;
    testConfig.rxHeader[2] = 0x55U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(receiveBytes(packet, sizeof(packet)) == VALID);
    uartSimArrive(UART_CHANNEL_0, packet, 1U);
    CHECK(receiveBytes(packet, sizeof(packet)) == (VALID | COMM | NOISE));
    CHECK(dataIs(data3, 3U));
}

static void receiveReportsWrongCrc(void)
{
    uint8_t packet[sizeof(packet3)];
    size_t i;

    /* One wrong bit in the data or in the CRC */
    for (i = 5U; i < sizeof(packet); i++)
    {
        setUpAndInit();
        memcpy(packet, packet3, sizeof(packet));
        packet[i] ^= 0x10U;
        CHECK(receiveBytes(packet, sizeof(packet)) == (COMM | CRC));
        CHECK(readStatus() == SERIAL_PORT_NO_DATA);
        CHECK(testRxData[0] == CANARY);   /* Wrong data is never written to rxData */
        CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    }
}

static void receiveNeverAcceptsPacketWithWrongBit(void)
{
    uint8_t packet[sizeof(packet3)];
    size_t bit;
    unsigned int call;

    for (bit = 0U; bit < (8U * sizeof(packet)); bit++)
    {
        setUpAndInit();
        memcpy(packet, packet3, sizeof(packet));
        packet[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
        uartSimArrive(UART_CHANNEL_0, packet, sizeof(packet));
        for (call = 0U; call < 3U; call++)
        {
            CHECK((receive() & VALID) == 0U);
        }
        CHECK(readStatus() == SERIAL_PORT_NO_DATA);
    }
}

static void receiveReportsHardwareError(void)
{
    size_t position;

    /* An error at every position drops the unfinished packet, the next one is received */
    for (position = 0U; position < sizeof(packet3); position++)
    {
        setUpAndInit();
        uartSimArrive(UART_CHANNEL_0, packet3, position);
        uartSimArriveError(UART_CHANNEL_0);
        CHECK(receive() == (COMM | HARDWARE));
        CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    }
}

static void receiveLimitsHardwareErrorsPerCall(void)
{
    size_t i;

    setUpAndInit();
    for (i = 0U; i < (SERIAL_PORT_READ_LIMIT + 1U); i++)
    {
        uartSimArriveError(UART_CHANNEL_0);
    }
    CHECK(receive() == (COMM | HARDWARE | OVERRUN));
    CHECK(uartSimWaiting(UART_CHANNEL_0) == 1U);
}

static void receiveReportsTimeout(void)
{
    unsigned int call;

    setUpAndInit();
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(receive() == 0U);
    }
    for (; call < (3U * TIMEOUT_CALLS); call++)
    {
        CHECK(receive() == (COMM | TIMEOUT));
    }
    CHECK(testPort.callsWithoutPacket == TIMEOUT_CALLS);     /* The counter cannot overflow */

    /* A valid packet ends the timeout and restarts the counter */
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(receive() == 0U);
    }
    CHECK(receive() == (COMM | TIMEOUT));
}

static void receiveTimeoutDropsUnfinishedPacket(void)
{
    unsigned int call;

    setUpAndInit();
    CHECK(receiveBytes(packet3, 7U) == 0U);
    for (call = 2U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(receive() == 0U);
    }
    CHECK(receive() == (COMM | TIMEOUT));
    CHECK(receiveBytes(packet3, 7U) == (COMM | TIMEOUT));
    CHECK(receiveBytes(&packet3[7], sizeof(packet3) - 7U) == VALID);

    /* The same again while the timeout is already present */
    for (call = 0U; call < TIMEOUT_CALLS; call++)
    {
        (void)receive();
    }
    CHECK(receiveBytes(packet3, 7U) == (COMM | TIMEOUT));
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(receive() == (COMM | TIMEOUT));
    }
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
}

static void receiveAcceptsSlowPacketAtAnyTime(void)
{
    unsigned int wait;
    unsigned int call;

    /* The packet takes TIMEOUT_CALLS calls from its header on. It starts before, at and after a timeout. */
    for (wait = 0U; wait <= (3U * TIMEOUT_CALLS); wait++)
    {
        setUpAndInit();
        for (call = 0U; call < wait; call++)
        {
            (void)receive();
        }
        (void)receiveBytes(packet3, 3U);
        for (call = 2U; call < TIMEOUT_CALLS; call++)
        {
            (void)receiveBytes(&packet3[call + 1U], 1U);
        }
        CHECK(receiveBytes(&packet3[TIMEOUT_CALLS + 1U], sizeof(packet3) - (TIMEOUT_CALLS + 1U)) == VALID);
    }
}

static void receiveTimeoutAfterOneCall(void)
{
    setUp();
    testConfig.rxTimeoutCalls = 1U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    CHECK(receive() == (COMM | TIMEOUT));
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(receive() == (COMM | TIMEOUT));
}

static void receiveTimeoutCanBeSwitchedOff(void)
{
    unsigned int call;

    setUp();
    testConfig.rxTimeoutCalls = 0U;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    for (call = 0U; call < 100U; call++)
    {
        CHECK(receive() == 0U);
    }

    /* An unfinished packet is kept, however long it takes */
    CHECK(receiveBytes(packet3, 7U) == 0U);
    for (call = 0U; call < 100U; call++)
    {
        CHECK(receive() == 0U);
    }
    CHECK(receiveBytes(&packet3[7], sizeof(packet3) - 7U) == VALID);
}

static void receiveReportsSeveralErrorsTogether(void)
{
    setUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x00U, 0x01U, 0x02U, 0x03U) == (COMM | LENGTH | NOISE));
    setUpAndInit();
    uartSimArriveError(UART_CHANNEL_0);
    CHECK(receiveBytes(wrongCrc, sizeof(wrongCrc)) == (COMM | HARDWARE | CRC));
}

static void receiveRejectsNullArgument(void)
{
    CHECK(serialPortReceive(NULL) == SERIAL_PORT_ERROR_NULL_POINTER);
}

/* ------------------------------------------------------------------ Flags */

static void getFlagsRejectsNullArguments(void)
{
    serialPortFlags_t flags;

    setUpAndInit();
    CHECK(serialPortGetFlags(NULL, &flags) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(serialPortGetFlags(&testPort, NULL) == SERIAL_PORT_ERROR_NULL_POINTER);
}

static void getFlagsWithoutInitReportsAnError(void)
{
    serialPortFlags_t flags;

    setUp();
    CHECK(serialPortGetFlags(&testPort, &flags) == SERIAL_PORT_OK);
    CHECK((flags.dataValid == SERIAL_PORT_FALSE) && (flags.commError == SERIAL_PORT_TRUE));
    CHECK(flags.stateError == SERIAL_PORT_TRUE);
}

/* ------------------------------------------------------------------- Read */

static void readDataDeliversEveryPacketOnce(void)
{
    setUpAndInit();
    CHECK(readStatus() == SERIAL_PORT_NO_DATA);
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(dataIs(data3, 3U));          /* Reads two times, there must be no data the second time */

    /* Data that was not read stays when nothing or something wrong arrives */
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(receive() == 0U);
    CHECK(receiveBytes(wrongCrc, sizeof(wrongCrc)) == (COMM | CRC));
    CHECK(dataIs(data3, 3U));
}

static void readDataRejectsNullArguments(void)
{
    uint8_t data[LONGEST_DATA];
    uint16_t length = 0U;

    setUpAndInit();
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(serialPortReadData(NULL, data, sizeof(data), &length) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(serialPortReadData(&testPort, NULL, sizeof(data), &length) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(serialPortReadData(&testPort, data, sizeof(data), NULL) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(dataIs(data3, 3U));
}

static void readDataChecksDestinationSize(void)
{
    uint8_t data[3] = {CANARY, CANARY, CANARY};
    uint16_t length = 0xEEEEU;

    setUpAndInit();
    CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
    CHECK(serialPortReadData(&testPort, data, 2U, &length) == SERIAL_PORT_ERROR_READ_SIZE);
    CHECK(serialPortReadData(&testPort, data, 0U, &length) == SERIAL_PORT_ERROR_READ_SIZE);
    CHECK((data[0] == CANARY) && (length == 0xEEEEU));

    /* The data can still be read */
    CHECK(serialPortReadData(&testPort, data, 3U, &length) == SERIAL_PORT_OK);
    CHECK((length == 3U) && (memcmp(data, data3, 3U) == 0));
}

/* ------------------------------------------------- Single bit errors (SEU) */

static unsigned int countBits(unsigned int value)
{
    unsigned int count = 0U;

    for (; value != 0U; value >>= 1U)
    {
        count += value & 1U;
    }
    return count;
}

static void seuValuesDifferInManyBits(void)
{
    unsigned int status;

    CHECK((SERIAL_PORT_TRUE ^ SERIAL_PORT_FALSE) == 0xFFFFU);
    for (status = (unsigned int)SERIAL_PORT_NO_DATA; status <= (unsigned int)SERIAL_PORT_ERROR_STATE; status++)
    {
        CHECK(countBits(status ^ (unsigned int)SERIAL_PORT_OK) >= 6U);
    }
}

static void seuFlags(void)
{
    const size_t first = 8U * offsetof(serialPort_t, flags);
    serialPortFlags_t flags;
    size_t bit;

    /* All bits of the flags and of their mirror. The data itself can still be read. */
    CHECK(offsetof(serialPort_t, flagsMirror) == (offsetof(serialPort_t, flags) + sizeof(serialPortFlags_t)));
    for (bit = first; bit < (first + (16U * sizeof(serialPortFlags_t))); bit++)
    {
        setUpAndInit();
        CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
        flipBit(&testPort, bit);
        CHECK(serialPortGetFlags(&testPort, &flags) == SERIAL_PORT_OK);
        CHECK((flags.dataValid == SERIAL_PORT_FALSE) && (flags.commError == SERIAL_PORT_TRUE));
        CHECK(flags.stateError == SERIAL_PORT_TRUE);
        CHECK(dataIs(data3, 3U));
        CHECK(receive() == 0U);
    }
}

/* The object must not be used any more: no access to the UART, and the error is reported */
static void checkDisabled(void)
{
    uartSimArrive(UART_CHANNEL_0, packet3, sizeof(packet3));
    CHECK(serialPortSend(&testPort, data3, 3U) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(serialPortReceive(&testPort) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(flags(&testPort) == (COMM | STATE));
    CHECK(readStatus() == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK((uartSimWriteCount(UART_CHANNEL_0) == 0U) && (uartSimWaiting(UART_CHANNEL_0) == sizeof(packet3)));
}

static void seuInitFlagAndAddressOfTheSettings(void)
{
    static const struct { size_t offset; size_t size; } areas[] =
    {
        {offsetof(serialPort_t, isInitialized), sizeof(serialPortFlag_t)},
        {offsetof(serialPort_t, config), sizeof(testPort.config)},
        {offsetof(serialPort_t, configMirror), sizeof(testPort.configMirror)}
    };
    size_t area;
    size_t bit;

    for (area = 0U; area < COUNT_OF(areas); area++)
    {
        for (bit = 0U; bit < (8U * areas[area].size); bit++)
        {
            setUpAndInit();
            flipBit(&testPort, (8U * areas[area].offset) + bit);
            checkDisabled();

            /* A new initialization makes the port usable again */
            CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
            CHECK(receive() == VALID);
        }
    }
}

static void seuLengthOfTheData(void)
{
    const size_t first = 8U * offsetof(serialPort_t, unreadLength);
    size_t bit;

    /* All bits of the value and of the mirror */
    CHECK(offsetof(serialPort_t, unreadLengthMirror) == (offsetof(serialPort_t, unreadLength) + sizeof(uint32_t)));
    for (bit = first; bit < (first + 64U); bit++)
    {
        setUpAndInit();
        CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
        flipBit(&testPort, bit);
        CHECK(readStatus() == SERIAL_PORT_ERROR_STATE);
        CHECK(readStatus() == SERIAL_PORT_NO_DATA);

        /* Data that was read already is not delivered again */
        CHECK(receiveBytes(packet1, sizeof(packet1)) == VALID);
        CHECK(dataIs(data1, 1U));
        flipBit(&testPort, bit);
        CHECK(readStatus() == SERIAL_PORT_ERROR_STATE);
        CHECK(readStatus() == SERIAL_PORT_NO_DATA);
    }
}

static void seuWrongStateOfTheReceiver(void)
{
    static const uint32_t wrongCounts[] = {LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE, 0x80000000U, 0xFFFFFFFFU};
    static const uint8_t bytes[LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE] = {0U};
    size_t i;

    /* A position behind rxBuffer */
    for (i = 0U; i < COUNT_OF(wrongCounts); i++)
    {
        setUpAndInit();
        testPort.rxCount = wrongCounts[i];
        CHECK(RECEIVE(0x00U) == (COMM | STATE));
        checkGuards();
        CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
        CHECK(dataIs(data3, 3U));
    }

    /* A length with which the packet does not fit into rxBuffer. The first byte behind the end is dropped, the next
       three are noise. */
    setUpAndInit();
    CHECK(receiveBytes(packet3, 8U) == 0U);
    testPort.rxLength = LONGEST_DATA + 1U;
    CHECK(receiveBytes(bytes, LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE - 8U) == 0U);
    CHECK(receiveBytes(bytes, 4U) == (COMM | STATE | NOISE));
    checkGuards();
    CHECK(receiveBytes(packet3, sizeof(packet3)) == (VALID | COMM | NOISE));
    CHECK(dataIs(data3, 3U));

    /* A state that does not exist: every single bit of every state */
    for (i = 0U; i < 32U; i++)
    {
        size_t length;

        for (length = 0U; length < sizeof(packet3); length++)
        {
            setUpAndInit();
            CHECK(receiveBytes(packet3, length) == 0U);
            testPort.rxState ^= (uint32_t)1U << i;
            CHECK(RECEIVE(0x00U) == (COMM | STATE));
            CHECK(receiveBytes(packet3, sizeof(packet3)) == VALID);
        }
    }
}

/* Four packets with three data bytes each: 10 11 12, 20 21 22, 30 31 32, 40 41 42 */
#define STREAM_PACKETS 4U
#define STREAM_DATA    3U
#define STREAM_PACKET  (STREAM_DATA + SERIAL_PORT_OVERHEAD_SIZE)
#define STREAM_SIZE    (STREAM_PACKETS * STREAM_PACKET)

static uint8_t stream[STREAM_SIZE];

static void setUpStream(void)
{
    uint8_t data[STREAM_DATA];
    size_t length;
    size_t packet;
    size_t i;

    setUp();
    testConfig.txHeader[2] = testConfig.rxHeader[2];
    testConfig.rxTimeoutCalls = 2U * STREAM_SIZE;
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
    for (packet = 0U; packet < STREAM_PACKETS; packet++)
    {
        for (i = 0U; i < STREAM_DATA; i++)
        {
            data[i] = (uint8_t)((16U * (packet + 1U)) + i);
        }
        CHECK(serialPortSend(&testPort, data, STREAM_DATA) == SERIAL_PORT_OK);
        memcpy(&stream[packet * STREAM_PACKET], uartSimLastWrite(UART_CHANNEL_0, &length), STREAM_PACKET);
    }
}

/* Prepares the port for the stream once more. The settings are the ones of setUpStream(). */
static void restartStream(void)
{
    uartSimReset();
    CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
}

/* Flags after a bit error, compared in the way that serial_port.h requires. A wrong flag can have any value. */
static serialPortFlags_t readFlags(void)
{
    serialPortFlags_t copy;

    CHECK(serialPortGetFlags(&testPort, &copy) == SERIAL_PORT_OK);
    return copy;
}

/* Reads the data. If there is any, it has to be the data of a packet of the stream. Returns the number of the packet. */
static size_t readStreamPacket(bool *isErrorReported)
{
    /* The flag never promises data that is not there */
    const bool isDataPromised = (readFlags().dataValid == SERIAL_PORT_TRUE);
    uint8_t data[LONGEST_DATA];
    uint16_t length = 0U;
    size_t packet = STREAM_PACKETS;
    const serialPortStatus_t status = serialPortReadData(&testPort, data, sizeof(data), &length);

    if (status == SERIAL_PORT_OK)
    {
        packet = ((size_t)data[0] / 16U) - 1U;
        CHECK((length == STREAM_DATA) && (packet < STREAM_PACKETS));
        CHECK(memcmp(data, &stream[(packet * STREAM_PACKET) + 5U], STREAM_DATA) == 0);
    }
    else if (status != SERIAL_PORT_NO_DATA)
    {
        *isErrorReported = true;
    }
    else
    {
        CHECK(!isDataPromised);
    }

    return packet;
}

/* The packets arrive byte by byte. One bit of the object changes, before the bytes are received or before the data is read.
   If the object cannot be used any more, it is initialized again. */
static void playStream(size_t bit, size_t position, bool isBeforeRead)
{
    bool isReceived[STREAM_PACKETS + 1U] = {false};
    bool isErrorReported = false;
    size_t packet;
    size_t i;

    restartStream();
    for (i = 0U; i < STREAM_SIZE; i++)
    {
        if ((i == position) && (!isBeforeRead))
        {
            flipBit(&testPort, bit);
        }
        uartSimArrive(UART_CHANNEL_0, &stream[i], 1U);
        (void)serialPortReceive(&testPort);
        if ((i == position) && isBeforeRead)
        {
            flipBit(&testPort, bit);
        }
        isErrorReported = isErrorReported || (readFlags().commError != SERIAL_PORT_FALSE);
        packet = readStreamPacket(&isErrorReported);

        /* Data only comes directly after the last byte of its packet */
        CHECK((packet == STREAM_PACKETS) || (i == ((packet * STREAM_PACKET) + STREAM_PACKET - 1U)));
        isReceived[packet] = true;

        if (serialPortSend(&testPort, data1, 1U) == SERIAL_PORT_ERROR_NOT_INITIALIZED)
        {
            CHECK(serialPortInit(&testPort, &testConfig) == SERIAL_PORT_OK);
            isErrorReported = true;
        }
    }

    /* A loss at the end is found when more bytes arrive. After that the port works again. */
    for (i = 0U; i < 3U; i++)
    {
        uartSimArrive(UART_CHANNEL_0, stream, STREAM_PACKET);
        (void)serialPortReceive(&testPort);
        isErrorReported = isErrorReported || (readFlags().commError != SERIAL_PORT_FALSE);
    }
    CHECK(flags(&testPort) == VALID);

    /* Only the packet that was arriving and the one behind it can be lost, and the loss is reported */
    for (packet = 0U; packet < STREAM_PACKETS; packet++)
    {
        CHECK(isReceived[packet] || (isErrorReported && (packet >= (position / STREAM_PACKET)) &&
                                     (packet <= ((position / STREAM_PACKET) + 1U))));
    }
}

static void seuEveryBitOfTheObject(void)
{
    size_t bit;
    size_t position;

    setUpStream();
    for (bit = 0U; bit < (8U * sizeof(testPort)); bit++)
    {
        for (position = 0U; position < STREAM_SIZE; position++)
        {
            playStream(bit, position, false);
            playStream(bit, position, true);
        }
    }
    checkGuards();
}

static size_t bitDuringRead;    /* Bit for flipDuringRead() */

static void flipDuringRead(void)
{
    flipBit(&testPort, bitDuringRead);
}

static void seuEveryBitOfTheObjectDuringACall(void)
{
    const size_t waiting = (STREAM_PACKETS - 1U) * STREAM_PACKET;
    bool isErrorReported;
    size_t packet;

    /* Three packets are waiting, and one bit changes while serialPortReceive() reads them */
    setUpStream();
    for (bitDuringRead = 0U; bitDuringRead < (8U * sizeof(testPort)); bitDuringRead++)
    {
        restartStream();
        uartSimSetReadHook(flipDuringRead);
        uartSimArrive(UART_CHANNEL_0, stream, waiting);
        CHECK(serialPortReceive(&testPort) == SERIAL_PORT_OK);
        uartSimSetReadHook(NULL);
        isErrorReported = false;
        packet = readStreamPacket(&isErrorReported);
        CHECK((packet == (STREAM_PACKETS - 2U)) || isErrorReported);
        checkGuards();
    }
}

static void seuBuffers(void)
{
    static const struct { uint8_t *address; size_t size; } areas[] =
    {
        {testRxBuffer, sizeof(testRxBuffer) - 1U},
        {testRxData, sizeof(testRxData) - 1U}
    };
    uint8_t data[LONGEST_DATA];
    uint16_t length;
    serialPortStatus_t status;
    size_t area;
    size_t bit;
    size_t position;
    size_t i;

    /* The buffers have no mirror. A wrong bit damages this bit of the data at most, and never the next packet. */
    setUpAndInit();
    for (area = 0U; area < COUNT_OF(areas); area++)
    {
        for (bit = 0U; bit < (8U * areas[area].size); bit++)
        {
            for (position = 1U; position <= sizeof(packet3); position++)
            {
                (void)receiveBytes(packet3, position);
                flipBit(areas[area].address, bit);
                (void)receiveBytes(&packet3[position], sizeof(packet3) - position);
                status = serialPortReadData(&testPort, data, sizeof(data), &length);
                if (status == SERIAL_PORT_OK)
                {
                    CHECK(length == 3U);
                    for (i = 0U; i < (8U * sizeof(data3)); i++)
                    {
                        const bool isDifferent = (((data[i / 8U] ^ data3[i / 8U]) >> (i % 8U)) & 1) != 0;

                        CHECK((!isDifferent) || (i == (bit - ((area == 0U) ? 40U : 0U))));
                    }
                }
                else
                {
                    CHECK(status == SERIAL_PORT_NO_DATA);
                }

                /* A wrong bit in the header or in front of the CRC can leave noise */
                CHECK((receiveBytes(packet1, sizeof(packet1)) & VALID) != 0U);
                CHECK(dataIs(data1, 1U));
                checkGuards();
            }
        }
    }
}

/* ---------------------------------------------------------- Several ports */

static void portsExampleSettingsWork(void)
{
    static const uint8_t received0[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x10U, 0x00U, 0x01U, 0x02U, 0x03U, 0x04U, 0x05U, 0x06U, 0x07U,
                                        0x08U, 0x09U, 0x0AU, 0x0BU, 0x0CU, 0x0DU, 0x0EU, 0x0FU, 0x39U, 0x3BU, 0x1EU, 0x2FU};
    static const uint8_t received1[] = {0x10U, 0x20U, 0x30U, 0x10U, 0x00U, 0x70U, 0x71U, 0x72U, 0x73U, 0x74U, 0x75U, 0x76U, 0x77U,
                                        0x78U, 0x79U, 0x7AU, 0x7BU, 0x7CU, 0x7DU, 0x7EU, 0x7FU, 0x3AU, 0x60U, 0x13U, 0x8EU};
    static const uint8_t sent0[] = {0xAAU, 0x55U, 0x02U, 0x00U, 0x02U, 0xC0U, 0xDEU, 0xF1U, 0x21U, 0x65U, 0x89U};
    static const uint8_t sent1[] = {0x10U, 0x20U, 0x31U, 0x02U, 0x00U, 0xC0U, 0xDEU, 0xA6U, 0x37U, 0xC7U, 0x61U};
    static const uint8_t data[] = {0xC0U, 0xDEU};
    static serialPort_t port[SERIAL_PORT_ID_COUNT];
    const uint8_t *sent;
    size_t length;

    uartSimReset();
    CHECK(serialPortInit(&port[0], &serialPortConfigTable[SERIAL_PORT_ID_UART0]) == SERIAL_PORT_OK);
    CHECK(serialPortInit(&port[1], &serialPortConfigTable[SERIAL_PORT_ID_UART1]) == SERIAL_PORT_OK);

    /* Each object only uses its own UART, header and buffers */
    CHECK(serialPortSend(&port[0], data, 2U) == SERIAL_PORT_OK);
    CHECK(uartSimWriteCount(UART_CHANNEL_1) == 0U);
    sent = uartSimLastWrite(UART_CHANNEL_0, &length);
    CHECK((length == sizeof(sent0)) && (memcmp(sent, sent0, sizeof(sent0)) == 0));
    CHECK(serialPortSend(&port[1], data, 2U) == SERIAL_PORT_OK);
    CHECK(uartSimWriteCount(UART_CHANNEL_0) == 1U);
    sent = uartSimLastWrite(UART_CHANNEL_1, &length);
    CHECK((length == sizeof(sent1)) && (memcmp(sent, sent1, sizeof(sent1)) == 0));

    uartSimArrive(UART_CHANNEL_1, received1, sizeof(received1));
    CHECK(serialPortReceive(&port[0]) == SERIAL_PORT_OK);
    CHECK(flags(&port[0]) == 0U);
    CHECK(serialPortReceive(&port[1]) == SERIAL_PORT_OK);
    CHECK(flags(&port[1]) == VALID);
    uartSimArrive(UART_CHANNEL_0, received0, sizeof(received0));
    CHECK(serialPortReceive(&port[0]) == SERIAL_PORT_OK);
    CHECK(flags(&port[0]) == VALID);
    CHECK(portDataIs(&port[0], &received0[5], 16U));
    CHECK(portDataIs(&port[1], &received1[5], 16U));
}

static void portsExampleSettingsFitTheirBuffers(void)
{
    static const uint8_t data[SERIAL_PORT_UART0_TX_DATA_SIZE + SERIAL_PORT_UART1_TX_DATA_SIZE] = {0U};
    static serialPort_t port[SERIAL_PORT_ID_COUNT];
    static serialPort_t sender;
    static uint8_t txBuffer[SERIAL_PORT_DATA_SIZE_MAX + SERIAL_PORT_OVERHEAD_SIZE];
    static uint8_t longest[SERIAL_PORT_UART0_RX_DATA_SIZE + SERIAL_PORT_UART1_RX_DATA_SIZE];
    static const uint16_t shortest[SERIAL_PORT_ID_COUNT] = {1U, SERIAL_PORT_UART1_RX_DATA_SIZE};
    serialPortConfig_t config;
    uint16_t dataLength;
    size_t i;
    const uint8_t *sent;
    unsigned int call;
    size_t length;
    uint8_t id;

    uartSimReset();
    CHECK(serialPortInit(&port[0], &serialPortConfigTable[SERIAL_PORT_ID_UART0]) == SERIAL_PORT_OK);
    CHECK(serialPortInit(&port[1], &serialPortConfigTable[SERIAL_PORT_ID_UART1]) == SERIAL_PORT_OK);
    CHECK(serialPortSend(&port[0], data, SERIAL_PORT_UART0_TX_DATA_SIZE) == SERIAL_PORT_OK);
    CHECK(serialPortSend(&port[0], data, SERIAL_PORT_UART0_TX_DATA_SIZE + 1U) == SERIAL_PORT_ERROR_TX_LENGTH);
    CHECK(serialPortSend(&port[1], data, SERIAL_PORT_UART1_TX_DATA_SIZE) == SERIAL_PORT_OK);
    CHECK(serialPortSend(&port[1], data, SERIAL_PORT_UART1_TX_DATA_SIZE + 1U) == SERIAL_PORT_ERROR_TX_LENGTH);

    /* Shortest and longest packet, sent by an object with the receive header. The UART has the number of the port. */
    memset(longest, 0x5A, sizeof(longest));
    for (id = 0U; id < SERIAL_PORT_ID_COUNT; id++)
    {
        config = serialPortConfigTable[id];
        memcpy(config.txHeader, config.rxHeader, sizeof(config.txHeader));
        config.txBuffer = txBuffer;
        config.txBufferSize = sizeof(txBuffer);
        CHECK(serialPortInit(&sender, &config) == SERIAL_PORT_OK);
        for (i = 0U; i < 2U; i++)
        {
            dataLength = (i == 0U) ? shortest[id] : config.rxLengthMax;
            CHECK(serialPortSend(&sender, longest, dataLength) == SERIAL_PORT_OK);
            sent = uartSimLastWrite(id, &length);
            uartSimArrive(id, sent, length);
            CHECK(serialPortReceive(&port[id]) == SERIAL_PORT_OK);
            CHECK(flags(&port[id]) == VALID);
            CHECK(portDataIs(&port[id], longest, dataLength));
        }
    }

    /* Only UART0 is monitored for a timeout */
    for (call = 1U; call < serialPortConfigTable[SERIAL_PORT_ID_UART0].rxTimeoutCalls; call++)
    {
        CHECK((serialPortReceive(&port[0]) == SERIAL_PORT_OK) && (flags(&port[0]) == 0U));
        CHECK((serialPortReceive(&port[1]) == SERIAL_PORT_OK) && (flags(&port[1]) == 0U));
    }
    CHECK((serialPortReceive(&port[0]) == SERIAL_PORT_OK) && (flags(&port[0]) == (COMM | TIMEOUT)));
    CHECK((serialPortReceive(&port[1]) == SERIAL_PORT_OK) && (flags(&port[1]) == 0U));
}

/* --------------------------------------------------- serial_port_config.c */

static void configUsesTheUartOfThePort(void)
{
    static const uint8_t channels[SERIAL_PORT_ID_COUNT] = {UART_CHANNEL_0, UART_CHANNEL_1};
    uint16_t events[SERIAL_PORT_READ_LIMIT];
    uint8_t id;

    for (id = 0U; id < SERIAL_PORT_ID_COUNT; id++)
    {
        uartSimReset();
        CHECK(serialPortConfigSend(id, data3, 3U) == SERIAL_PORT_TRUE);
        CHECK((uartSimWriteCount(channels[id]) == 1U) && (uartSimWriteCount(channels[1U - id]) == 0U));
        uartSimSetWriteResult(UART_FALSE);
        CHECK(serialPortConfigSend(id, data3, 3U) == SERIAL_PORT_FALSE);

        uartSimArrive(channels[id], data3, 1U);
        CHECK(serialPortConfigReceive((uint8_t)(1U - id), events) == 0U);
        CHECK(serialPortConfigReceive(id, events) == 1U);
    }
}

static void configReceiveReportsBytesAndErrors(void)
{
    static const uint8_t bytes[SERIAL_PORT_READ_LIMIT] = {0U};
    uint16_t events[SERIAL_PORT_READ_LIMIT];

    uartSimReset();
    CHECK(serialPortConfigReceive(SERIAL_PORT_ID_UART0, events) == 0U);
    uartSimArrive(UART_CHANNEL_0, data3, 1U);
    uartSimArriveError(UART_CHANNEL_0);
    uartSimArrive(UART_CHANNEL_0, &data3[1], 1U);
    CHECK(serialPortConfigReceive(SERIAL_PORT_ID_UART0, events) == 3U);
    CHECK((events[0] == 0x11U) && (events[1] > SERIAL_PORT_BYTE_MAX) && (events[2] == 0x22U));

    uartSimArrive(UART_CHANNEL_0, bytes, sizeof(bytes));
    uartSimArrive(UART_CHANNEL_0, bytes, 1U);
    CHECK(serialPortConfigReceive(SERIAL_PORT_ID_UART0, events) == SERIAL_PORT_READ_LIMIT);
    CHECK(uartSimWaiting(UART_CHANNEL_0) == 1U);
}

static void configSizesFitTogether(void)
{
    uint8_t id;

    /* The packets that arrive in 10 ms at 115200 baud (10 bits for a byte) fit into one call */
    CHECK(SERIAL_PORT_READ_LIMIT > ((115200U / 10U) / 100U));
    CHECK(SERIAL_PORT_READ_LIMIT <= UART_RX_BUFFER_SIZE);
    CHECK(SERIAL_PORT_BYTE_MAX == UART_EVENT_BYTE_MAX);
    for (id = 0U; id < SERIAL_PORT_ID_COUNT; id++)
    {
        CHECK(serialPortConfigTable[id].id == id);
    }
}

static void configCrcIsCrc32(void)
{
    static const uint8_t text[] = {'1', '2', '3', '4', '5', '6', '7', '8', '9'};
    static const uint8_t zero = 0U;
    uint32_t expected;
    uint32_t bit;
    uint32_t i;

    /* Check value of CRC-32 (IEEE 802.3) */
    CHECK(serialPortConfigCalculateCrc(SERIAL_PORT_ID_UART0, 0U, text, 9U) == 0xCBF43926U);
    CHECK(serialPortConfigCalculateCrc(SERIAL_PORT_ID_UART1, 0U, text, 9U) == 0xCBF43926U);
    CHECK(serialPortConfigCalculateCrc(SERIAL_PORT_ID_UART0, 0U, &zero, 1U) == 0xD202EF8DU);
    CHECK(serialPortConfigCalculateCrc(SERIAL_PORT_ID_UART0, 0U, &zero, 0U) == 0U);

    /* Every value of a byte, compared with the calculation bit by bit: this checks the whole table */
    for (i = 0U; i < 256U; i++)
    {
        const uint8_t data = (uint8_t)i;

        expected = 0xFFFFFFFFU ^ i;
        for (bit = 0U; bit < 8U; bit++)
        {
            expected = (expected >> 1U) ^ (((expected & 1U) != 0U) ? 0xEDB88320U : 0U);
        }
        CHECK(serialPortConfigCalculateCrc(SERIAL_PORT_ID_UART0, 0U, &data, 1U) == (expected ^ 0xFFFFFFFFU));
    }
}

static void configCrcCanBeCalculatedInParts(void)
{
    static const uint8_t text[] = {'1', '2', '3', '4', '5', '6', '7', '8', '9'};
    uint32_t crc;
    uint32_t first;

    for (first = 0U; first <= 9U; first++)
    {
        crc = serialPortConfigCalculateCrc(SERIAL_PORT_ID_UART0, 0U, text, first);
        CHECK(serialPortConfigCalculateCrc(SERIAL_PORT_ID_UART0, crc, &text[first], 9U - first) == 0xCBF43926U);
    }
}

/* ------------------------------------------------------------------- main */

typedef struct
{
    void (*run)(void);
    const char *name;
    const char *requirements;
} test_t;

#define TEST(function, requirements) {function, #function, requirements}

static const test_t tests[] =
{
    TEST(initAcceptsValidSettings, "SP-05"),
    TEST(initAcceptsLimits, "SP-08, SP-11, SP-12, SP-13, SP-14"),
    TEST(initDiscardsUnfinishedPacket, "SP-05"),
    TEST(initDiscardsUnreadData, "SP-05"),
    TEST(initRestartsTimeout, "SP-05"),
    TEST(initRejectsNullArguments, "SP-06"),
    TEST(initRejectsNullBuffers, "SP-07"),
    TEST(initRejectsUnknownId, "SP-08"),
    TEST(initRejectsOverlappingBuffers, "SP-09, SP-15"),
    TEST(initAcceptsAdjacentBuffers, "SP-09"),
    TEST(initRejectsBufferInTheObject, "SP-09"),
    TEST(initRejectsBufferOfAnotherPort, "SP-09"),
    TEST(initRejectsAddressOverflow, "SP-09"),
    TEST(initRejectsUnknownByteOrder, "SP-10"),
    TEST(initRejectsWrongTxBufferSize, "SP-11"),
    TEST(initRejectsWrongLengthRange, "SP-12"),
    TEST(initRejectsWrongRxBufferSize, "SP-13"),
    TEST(initRejectsSmallRxData, "SP-14"),
    TEST(initFailureDisablesObject, "SP-15"),
    TEST(sendBuildsPacketMsbFirst, "SP-01, SP-02, SP-03, SP-04, SP-16"),
    TEST(sendBuildsPacketLsbFirst, "SP-03, SP-04"),
    TEST(sendRejectsNullArguments, "SP-17"),
    TEST(sendChecksLength, "SP-18"),
    TEST(sendReportsHardwareError, "SP-19"),
    TEST(receiveDeliversPacketMsbFirst, "SP-01, SP-02, SP-03, SP-04, SP-27, SP-39"),
    TEST(receiveDeliversPacketLsbFirst, "SP-03, SP-27"),
    TEST(receiveAcceptsPacketInPieces, "SP-23, SP-27"),
    TEST(receiveClearsFlagsOfLastCall, "SP-21"),
    TEST(receiveKeepsLastOfSeveralPackets, "SP-22, SP-31, SP-37"),
    TEST(receiveKeepsLastValidPacketNextToDamagedOnes, "SP-26, SP-37"),
    TEST(receiveLimitsBytesPerCall, "SP-22, SP-38"),
    TEST(receiveContinuesInTheNextCall, "SP-22, SP-37, SP-38"),
    TEST(receiveAcceptsLengthLimits, "SP-25, SP-27"),
    TEST(receiveReportsWrongLength, "SP-25, SP-31"),
    TEST(receiveReportsWrongLengthOfFixedSizePacket, "SP-25"),
    TEST(receiveReportsNoise, "SP-24, SP-31"),
    TEST(receiveFindsPacketAfterNoise, "SP-24"),
    TEST(receiveFindsHeaderWithRepeatedBytes, "SP-24"),
    TEST(receiveReportsWrongCrc, "SP-26, SP-31"),
    TEST(receiveNeverAcceptsPacketWithWrongBit, "SP-24, SP-25, SP-26"),
    TEST(receiveReportsHardwareError, "SP-28, SP-31"),
    TEST(receiveLimitsHardwareErrorsPerCall, "SP-22, SP-28, SP-38"),
    TEST(receiveReportsTimeout, "SP-29, SP-31"),
    TEST(receiveTimeoutAfterOneCall, "SP-29"),
    TEST(receiveTimeoutDropsUnfinishedPacket, "SP-35"),
    TEST(receiveAcceptsSlowPacketAtAnyTime, "SP-35"),
    TEST(receiveTimeoutCanBeSwitchedOff, "SP-29, SP-35"),
    TEST(receiveReportsSeveralErrorsTogether, "SP-31"),
    TEST(receiveRejectsNullArgument, "SP-20"),
    TEST(getFlagsRejectsNullArguments, "SP-48"),
    TEST(getFlagsWithoutInitReportsAnError, "SP-48"),
    TEST(readDataDeliversEveryPacketOnce, "SP-39, SP-41"),
    TEST(readDataRejectsNullArguments, "SP-40"),
    TEST(readDataChecksDestinationSize, "SP-41"),
    TEST(seuValuesDifferInManyBits, "SP-42"),
    TEST(seuFlags, "SP-48"),
    TEST(seuInitFlagAndAddressOfTheSettings, "SP-15, SP-43"),
    TEST(seuLengthOfTheData, "SP-45"),
    TEST(seuWrongStateOfTheReceiver, "SP-30"),
    TEST(seuEveryBitOfTheObject, "SP-30, SP-43, SP-44, SP-45, SP-48"),
    TEST(seuEveryBitOfTheObjectDuringACall, "SP-30, SP-43, SP-44, SP-45, SP-48"),
    TEST(seuBuffers, "SP-49"),
    TEST(portsExampleSettingsWork, "SP-01, SP-16, SP-32"),
    TEST(portsExampleSettingsFitTheirBuffers, "SP-18, SP-27, SP-32"),
    TEST(configUsesTheUartOfThePort, "SP-32"),
    TEST(configReceiveReportsBytesAndErrors, "SP-22, SP-33"),
    TEST(configSizesFitTogether, "SP-22, SP-32"),
    TEST(configCrcIsCrc32, "SP-34"),
    TEST(configCrcCanBeCalculatedInParts, "SP-04, SP-34")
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
