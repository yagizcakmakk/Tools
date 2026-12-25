/**
 * @file  test_serial_port.c
 * @brief Requirement based tests of serial_port.c and serial_port_config.c.
 *
 * The expected packets were calculated with another CRC-32 implementation
 * (zlib), not with the code under test. The Seu tests change single bits in the
 * memory of the driver. The numbers in the test table are the requirements in
 * README.md.
 */
#include "serial_port.h"
#include "serial_port_config.h"
#include "uart_driver_sim.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

#define COUNT_OF(array) (sizeof(array) / sizeof((array)[0]))
#define CHECK(condition) Check((condition), #condition, __LINE__)

#define TIMEOUT_CALLS 5U
#define LONGEST_DATA  8U
#define READ_LIMIT    50U
#define CANARY        0xEEU

/* 11 22 33 and 44 as packets, header AA 55 01, MSB first */
static const uint8_t PACKET_3[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x03U, 0x11U, 0x22U, 0x33U, 0xF3U, 0x2DU, 0x70U, 0x07U};
static const uint8_t PACKET_1[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x01U, 0x44U, 0x29U, 0xA0U, 0x00U, 0x3DU};
/* 11 22 33 as packet, header AA 55 01, LSB first */
static const uint8_t PACKET_3_LSB[] = {0xAAU, 0x55U, 0x01U, 0x03U, 0x00U, 0x11U, 0x22U, 0x33U, 0x39U, 0xA5U, 0x38U, 0xA6U};
/* 44 as packet with a wrong bit in the CRC */
static const uint8_t WRONG_CRC[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x01U, 0x44U, 0x29U, 0xA0U, 0x00U, 0x3CU};
static const uint8_t DATA_3[] = {0x11U, 0x22U, 0x33U};
static const uint8_t DATA_1[] = {0x44U};

/* Buffers of the port under test, with one guard byte behind each of them */
static uint8_t s_txBuffer[32U + 1U];
static uint8_t s_rxBuffer[LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE + 1U];
static uint8_t s_rxData[LONGEST_DATA + 1U];
static uint8_t s_rxDataMirror[LONGEST_DATA + 1U];

static SerialPort_Config_t s_config;
static SerialPort_t        s_port;
static unsigned int        s_failures;

static void Check(bool condition, const char *text, int line)
{
    if (!condition)
    {
        s_failures++;
        printf("    line %d: %s\n", line, text);
    }
}

/* Valid settings for 1 to 8 received data bytes on UART0 */
static void SetUp(void)
{
    static const SerialPort_Config_t config =
    {
        .id = SERIAL_PORT_ID_UART0,
        .byteOrder = SERIAL_PORT_MSB_FIRST,
        .txHeader = {0xAAU, 0x55U, 0x02U},
        .txBuffer = s_txBuffer,
        .txBufferSize = sizeof(s_txBuffer) - 1U,
        .rxHeader = {0xAAU, 0x55U, 0x01U},
        .rxLengthMin = 1U,
        .rxLengthMax = LONGEST_DATA,
        .rxBuffer = s_rxBuffer,
        .rxBufferSize = sizeof(s_rxBuffer) - 1U,
        .rxData = s_rxData,
        .rxDataMirror = s_rxDataMirror,
        .rxDataSize = sizeof(s_rxData) - 1U,
        .rxReadLimit = READ_LIMIT,
        .rxTimeoutCalls = TIMEOUT_CALLS
    };

    UartSim_Reset();
    memset(s_txBuffer, (int)CANARY, sizeof(s_txBuffer));
    memset(s_rxBuffer, (int)CANARY, sizeof(s_rxBuffer));
    memset(s_rxData, (int)CANARY, sizeof(s_rxData));
    memset(s_rxDataMirror, (int)CANARY, sizeof(s_rxDataMirror));
    memset(&s_port, 0, sizeof(s_port));
    s_config = config;
}

static void SetUpAndInit(void)
{
    SetUp();
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
}

static void CheckGuards(void)
{
    CHECK(s_txBuffer[sizeof(s_txBuffer) - 1U] == CANARY);
    CHECK(s_rxBuffer[sizeof(s_rxBuffer) - 1U] == CANARY);
    CHECK(s_rxData[sizeof(s_rxData) - 1U] == CANARY);
    CHECK(s_rxDataMirror[sizeof(s_rxDataMirror) - 1U] == CANARY);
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

static unsigned int Bit(SerialPort_Flag_t flag, unsigned int bit)
{
    CHECK((flag == SERIAL_PORT_TRUE) || (flag == SERIAL_PORT_FALSE));
    return (flag == SERIAL_PORT_TRUE) ? bit : 0U;
}

static unsigned int Flags(const SerialPort_t *port)
{
    const SerialPort_Flags_t *f = &port->flags;

    return Bit(f->dataValid, VALID) | Bit(f->commError, COMM) | Bit(f->noiseError, NOISE) | Bit(f->lengthError, LENGTH) |
           Bit(f->crcError, CRC) | Bit(f->timeoutError, TIMEOUT) | Bit(f->overrunError, OVERRUN) |
           Bit(f->hardwareError, HARDWARE) | Bit(f->stateError, STATE);
}

/* Calls SerialPort_Receive() once and returns the flags */
static unsigned int Receive(void)
{
    CHECK(SerialPort_Receive(&s_port) == SERIAL_PORT_OK);
    return Flags(&s_port);
}

/* Lets bytes arrive, calls SerialPort_Receive() once and returns the flags */
static unsigned int ReceiveBytes(const uint8_t *data, size_t length)
{
    UartSim_Arrive(UART_CHANNEL_0, data, length);
    return Receive();
}

#define RECEIVE(...) ReceiveBytes((const uint8_t[]){__VA_ARGS__}, sizeof((const uint8_t[]){__VA_ARGS__}))

/* Reads the data. It has to be the expected one, and a second attempt must not return it again. */
static bool PortDataIs(SerialPort_t *port, const uint8_t *data, uint16_t length)
{
    static uint8_t received[1000];
    uint16_t receivedLength = 0U;

    return (SerialPort_ReadData(port, received, sizeof(received), &receivedLength) == SERIAL_PORT_OK) &&
           (receivedLength == length) && (memcmp(received, data, length) == 0) &&
           (SerialPort_ReadData(port, received, sizeof(received), &receivedLength) == SERIAL_PORT_NO_DATA);
}

static bool DataIs(const uint8_t *data, uint16_t length)
{
    return PortDataIs(&s_port, data, length);
}

/* Reads the data and returns the result. If there is no data, the destination must stay as it is. */
static SerialPort_Status_t ReadStatus(void)
{
    uint8_t data[LONGEST_DATA];
    uint16_t length = 0xEEEEU;
    SerialPort_Status_t status;
    size_t i;

    memset(data, (int)CANARY, sizeof(data));
    status = SerialPort_ReadData(&s_port, data, sizeof(data), &length);
    CHECK((status == SERIAL_PORT_OK) || (length == 0xEEEEU));
    for (i = 0U; (status == SERIAL_PORT_NO_DATA) && (i < sizeof(data)); i++)
    {
        CHECK(data[i] == CANARY);
    }
    return status;
}

static void FlipBit(void *memory, size_t bit)
{
    ((uint8_t *)memory)[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
}

/* ------------------------------------------------------------------- Init */

static void Init_AcceptsValidSettings(void)
{
    SetUp();
    memset(&s_port, 0xFF, sizeof(s_port));      /* The object does not have to be cleared before */
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(Flags(&s_port) == 0U);
    CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(DataIs(DATA_3, 3U));
}

static void Init_AcceptsLimits(void)
{
    SetUp();
    s_config.id           = SERIAL_PORT_ID_COUNT - 1U;
    s_config.txBufferSize = SERIAL_PORT_OVERHEAD_SIZE + 1U;
    s_config.rxLengthMin  = LONGEST_DATA;
    s_config.rxReadLimit  = 2U * (LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE);
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
}

static void Init_DiscardsUnfinishedPacket(void)
{
    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_3, 7U) == 0U);
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
}

static void Init_DiscardsUnreadData(void)
{
    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(Flags(&s_port) == 0U);
    CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
}

static void Init_RestartsTimeout(void)
{
    unsigned int call;

    SetUpAndInit();
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(Receive() == 0U);
    }
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(Receive() == 0U);
    }
    CHECK(Receive() == (COMM | TIMEOUT));
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(Receive() == 0U);
}

static void Init_RejectsNullArguments(void)
{
    SetUp();
    CHECK(SerialPort_Init(NULL, &s_config) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(SerialPort_Init(&s_port, NULL) == SERIAL_PORT_ERROR_NULL_POINTER);
}

static void Init_RejectsNullBuffers(void)
{
    SetUp();
    s_config.txBuffer = NULL;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_NULL_POINTER);
    SetUp();
    s_config.rxBuffer = NULL;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_NULL_POINTER);
    SetUp();
    s_config.rxData = NULL;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_NULL_POINTER);
    SetUp();
    s_config.rxDataMirror = NULL;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_NULL_POINTER);
}

static void Init_RejectsUnknownId(void)
{
    SetUp();
    s_config.id = SERIAL_PORT_ID_COUNT;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_ID);
    s_config.id = 0xFFU;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_ID);
}

static void Init_RejectsSharedBuffers(void)
{
    SetUp();
    s_config.txBuffer = s_rxBuffer;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_SHARED_BUFFER);
    SetUp();
    s_config.txBuffer = s_rxData;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_SHARED_BUFFER);
    SetUp();
    s_config.txBuffer = s_rxDataMirror;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_SHARED_BUFFER);
    SetUp();
    s_config.rxData = s_rxBuffer;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_SHARED_BUFFER);
    SetUp();
    s_config.rxDataMirror = s_rxBuffer;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_SHARED_BUFFER);
    SetUp();
    s_config.rxDataMirror = s_rxData;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_SHARED_BUFFER);
}

static void Init_RejectsUnknownByteOrder(void)
{
    SetUp();
    s_config.byteOrder = (SerialPort_ByteOrder_t)2;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_BYTE_ORDER);
}

static void Init_RejectsSmallTxBuffer(void)
{
    SetUp();
    s_config.txBufferSize = SERIAL_PORT_OVERHEAD_SIZE;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_TX_BUFFER_SIZE);
    s_config.txBufferSize = 0U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_TX_BUFFER_SIZE);
}

static void Init_RejectsWrongLengthRange(void)
{
    SetUp();
    s_config.rxLengthMin = 0U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_RX_LENGTH_RANGE);
    s_config.rxLengthMin = LONGEST_DATA + 1U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_RX_LENGTH_RANGE);
}

static void Init_RejectsSmallRxBuffer(void)
{
    SetUp();
    s_config.rxBufferSize = LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE - 1U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_RX_BUFFER_SIZE);

    /* The sum must not wrap around at 16 bits */
    s_config.rxLengthMax = 0xFFFFU;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_RX_BUFFER_SIZE);
}

static void Init_RejectsSmallRxData(void)
{
    SetUp();
    s_config.rxDataSize = LONGEST_DATA - 1U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_RX_DATA_SIZE);
}

static void Init_RejectsSmallReadLimit(void)
{
    /* Two of the longest packets have to fit into one call */
    SetUp();
    s_config.rxReadLimit = (2U * (LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE)) - 1U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_RX_READ_LIMIT);
    s_config.rxReadLimit = 0U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_RX_READ_LIMIT);
}

static void Init_FailureDisablesObject(void)
{
    SetUp();
    CHECK(SerialPort_Send(&s_port, DATA_3, 3U) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(SerialPort_Receive(&s_port) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(Flags(&s_port) == (COMM | STATE));
    CHECK(ReadStatus() == SERIAL_PORT_ERROR_NOT_INITIALIZED);

    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    s_config.rxDataSize = 0U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_ERROR_RX_DATA_SIZE);
    UartSim_Arrive(UART_CHANNEL_0, PACKET_3, sizeof(PACKET_3));
    CHECK(SerialPort_Send(&s_port, DATA_3, 3U) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(SerialPort_Receive(&s_port) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(Flags(&s_port) == (COMM | STATE));
    CHECK(ReadStatus() == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(UartSim_WriteCount(UART_CHANNEL_0) == 0U);
    CHECK(UartSim_Waiting(UART_CHANNEL_0) == sizeof(PACKET_3));
}

/* ------------------------------------------------------------------- Send */

static void Send_BuildsPacketMsbFirst(void)
{
    static const uint8_t expected[] = {0xAAU, 0x55U, 0x02U, 0x00U, 0x03U, 0x11U, 0x22U, 0x33U, 0x75U, 0xB9U, 0x02U, 0xA9U};
    const uint8_t *sent;
    size_t length;

    SetUpAndInit();
    CHECK(SerialPort_Send(&s_port, DATA_3, 3U) == SERIAL_PORT_OK);
    sent = UartSim_LastWrite(UART_CHANNEL_0, &length);
    CHECK(UartSim_WriteCount(UART_CHANNEL_0) == 1U);
    CHECK(length == sizeof(expected));
    CHECK(memcmp(sent, expected, sizeof(expected)) == 0);
    CHECK(memcmp(s_txBuffer, expected, sizeof(expected)) == 0);
    CHECK(s_txBuffer[sizeof(expected)] == CANARY);
}

static void Send_BuildsPacketLsbFirst(void)
{
    static const uint8_t expected[] = {0xAAU, 0x55U, 0x02U, 0x03U, 0x00U, 0x11U, 0x22U, 0x33U, 0x97U, 0xD7U, 0xACU, 0x20U};
    const uint8_t *sent;
    size_t length;

    SetUp();
    s_config.byteOrder = SERIAL_PORT_LSB_FIRST;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(SerialPort_Send(&s_port, DATA_3, 3U) == SERIAL_PORT_OK);
    sent = UartSim_LastWrite(UART_CHANNEL_0, &length);
    CHECK((length == sizeof(expected)) && (memcmp(sent, expected, sizeof(expected)) == 0));
}

static void Send_RejectsNullArguments(void)
{
    SetUpAndInit();
    CHECK(SerialPort_Send(NULL, DATA_3, 3U) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(SerialPort_Send(&s_port, NULL, 3U) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(UartSim_WriteCount(UART_CHANNEL_0) == 0U);
}

static void Send_ChecksLength(void)
{
    static const uint8_t data[64] = {0U};
    const uint16_t longest = 32U - SERIAL_PORT_OVERHEAD_SIZE;
    size_t length;

    SetUpAndInit();
    CHECK(SerialPort_Send(&s_port, data, 0U) == SERIAL_PORT_ERROR_TX_LENGTH);
    CHECK(SerialPort_Send(&s_port, data, longest + 1U) == SERIAL_PORT_ERROR_TX_LENGTH);
    CHECK(SerialPort_Send(&s_port, data, 0xFFFFU) == SERIAL_PORT_ERROR_TX_LENGTH);
    CHECK(UartSim_WriteCount(UART_CHANNEL_0) == 0U);
    CheckGuards();

    CHECK(SerialPort_Send(&s_port, data, 1U) == SERIAL_PORT_OK);
    CHECK(SerialPort_Send(&s_port, data, longest) == SERIAL_PORT_OK);
    (void)UartSim_LastWrite(UART_CHANNEL_0, &length);
    CHECK(length == 32U);
    CheckGuards();
}

static void Send_ReportsHardwareError(void)
{
    SetUpAndInit();
    UartSim_SetWriteResult(UART_FALSE);
    CHECK(SerialPort_Send(&s_port, DATA_3, 3U) == SERIAL_PORT_ERROR_TX_HARDWARE);
    UartSim_SetWriteResult(UART_TRUE);
    CHECK(SerialPort_Send(&s_port, DATA_3, 3U) == SERIAL_PORT_OK);
}

/* ---------------------------------------------------------------- Receive */

static void Receive_DeliversPacketMsbFirst(void)
{
    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(DataIs(DATA_3, 3U));
    CHECK(s_rxData[3] == CANARY);
}

static void Receive_DeliversPacketLsbFirst(void)
{
    SetUp();
    s_config.byteOrder = SERIAL_PORT_LSB_FIRST;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(ReceiveBytes(PACKET_3_LSB, sizeof(PACKET_3_LSB)) == VALID);
    CHECK(DataIs(DATA_3, 3U));
}

static void Receive_AcceptsPacketInPieces(void)
{
    /* Values of the state for header, length, data and CRC, and the field that is expected after each byte of PACKET_3 */
    enum { HEADER_STATE = 0x55AA, LENGTH_STATE = 0xAA55, DATA_STATE = 0x5AA5, CRC_STATE = 0xA55A };
    static const uint32_t next[] = {HEADER_STATE, HEADER_STATE, LENGTH_STATE, LENGTH_STATE, DATA_STATE, DATA_STATE, DATA_STATE,
                                    CRC_STATE, CRC_STATE, CRC_STATE, CRC_STATE, HEADER_STATE};
    unsigned int packet;
    size_t i;

    SetUp();
    s_config.rxTimeoutCalls = 0U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    for (packet = 0U; packet < 2U; packet++)
    {
        for (i = 0U; i < (sizeof(PACKET_3) - 1U); i++)
        {
            CHECK(ReceiveBytes(&PACKET_3[i], 1U) == 0U);
            CHECK(s_port.state.value == next[i]);
            CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);     /* Nothing is delivered before the CRC is checked */
        }
        CHECK(ReceiveBytes(&PACKET_3[i], 1U) == VALID);
        CHECK(s_port.state.value == next[i]);
        CHECK(DataIs(DATA_3, 3U));
    }
}

static void Receive_ClearsFlagsOfLastCall(void)
{
    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(Receive() == 0U);
    CHECK(RECEIVE(0x00U, 0x00U, 0x00U) == (COMM | NOISE));
    CHECK(Receive() == 0U);
}

static void Receive_KeepsLastOfSeveralPackets(void)
{
    SetUpAndInit();
    UartSim_Arrive(UART_CHANNEL_0, PACKET_1, sizeof(PACKET_1));
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (VALID | COMM | OVERRUN));
    CHECK(UartSim_Waiting(UART_CHANNEL_0) == 0U);
    CHECK(DataIs(DATA_3, 3U));
    CHECK(Receive() == 0U);

    UartSim_Arrive(UART_CHANNEL_0, PACKET_1, sizeof(PACKET_1));
    UartSim_Arrive(UART_CHANNEL_0, PACKET_3, sizeof(PACKET_3));
    CHECK(ReceiveBytes(PACKET_1, sizeof(PACKET_1)) == (VALID | COMM | OVERRUN));
    CHECK(DataIs(DATA_1, 1U));

    /* One packet per call is not an overrun, whether it is read or not */
    CHECK(ReceiveBytes(PACKET_1, sizeof(PACKET_1)) == VALID);
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(DataIs(DATA_3, 3U));
}

static void Receive_KeepsLastValidPacketNextToDamagedOnes(void)
{
    /* The damaged packet is the last one: the packet before it is delivered, there is only one valid packet */
    SetUpAndInit();
    UartSim_Arrive(UART_CHANNEL_0, PACKET_3, sizeof(PACKET_3));
    CHECK(ReceiveBytes(WRONG_CRC, sizeof(WRONG_CRC)) == (VALID | COMM | CRC));
    CHECK(DataIs(DATA_3, 3U));

    /* The damaged packet is between two valid ones */
    UartSim_Arrive(UART_CHANNEL_0, PACKET_1, sizeof(PACKET_1));
    UartSim_Arrive(UART_CHANNEL_0, WRONG_CRC, sizeof(WRONG_CRC));
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (VALID | COMM | CRC | OVERRUN));
    CHECK(DataIs(DATA_3, 3U));

    /* The second packet is not complete yet */
    UartSim_Arrive(UART_CHANNEL_0, PACKET_1, sizeof(PACKET_1));
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3) - 1U) == VALID);
    CHECK(DataIs(DATA_1, 1U));
    CHECK(ReceiveBytes(&PACKET_3[sizeof(PACKET_3) - 1U], 1U) == VALID);
    CHECK(DataIs(DATA_3, 3U));
}

static void Receive_StopsWhenNoByteIsWaiting(void)
{
    SetUpAndInit();
    CHECK(Receive() == 0U);
    CHECK(UartSim_PollCount(UART_CHANNEL_0) == 1U);
    CHECK(RECEIVE(0xAAU, 0x55U) == 0U);
    CHECK(UartSim_PollCount(UART_CHANNEL_0) == 4U);
}

static void Receive_LimitsBytesPerCall(void)
{
    static const uint8_t noise[READ_LIMIT + 10U] = {0U};

    /* One byte less than the limit: the call sees that no byte is left */
    SetUpAndInit();
    CHECK(ReceiveBytes(noise, READ_LIMIT - 1U) == (COMM | NOISE));
    CHECK(UartSim_PollCount(UART_CHANNEL_0) == READ_LIMIT);

    /* The limit is reached: something newer can still be waiting */
    CHECK(ReceiveBytes(noise, READ_LIMIT) == (COMM | NOISE | OVERRUN));
    CHECK(UartSim_PollCount(UART_CHANNEL_0) == (2U * READ_LIMIT));
    CHECK(ReceiveBytes(noise, sizeof(noise)) == (COMM | NOISE | OVERRUN));
    CHECK(UartSim_Waiting(UART_CHANNEL_0) == 10U);
    CHECK(Receive() == (COMM | NOISE));
    CHECK(UartSim_Waiting(UART_CHANNEL_0) == 0U);
}

static void Receive_AcceptsLengthLimits(void)
{
    /* 1 and 8 data bytes */
    static const uint8_t longest[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x08U, 0x01U, 0x02U, 0x03U, 0x04U,
                                      0x05U, 0x06U, 0x07U, 0x08U, 0xA2U, 0x59U, 0x49U, 0x2EU};

    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_1, sizeof(PACKET_1)) == VALID);
    CHECK(DataIs(DATA_1, 1U));
    CHECK(ReceiveBytes(longest, sizeof(longest)) == VALID);
    CHECK(DataIs(&longest[5], 8U));
    CheckGuards();
}

static void Receive_ReportsWrongLength(void)
{
    SetUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x00U) == (COMM | LENGTH));
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x09U) == (COMM | LENGTH));
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0xFFU, 0xFFU) == (COMM | LENGTH));
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x03U, 0x00U) == (COMM | LENGTH));   /* Wrong byte order */
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
}

static void Receive_ReportsWrongLengthOfFixedSizePacket(void)
{
    SetUp();
    s_config.rxLengthMin = 3U;
    s_config.rxLengthMax = 3U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x02U) == (COMM | LENGTH));
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x04U) == (COMM | LENGTH));
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
}

static void Receive_ReportsNoise(void)
{
    SetUpAndInit();

    /* One wrong byte at each position of the header */
    CHECK(RECEIVE(0xABU, 0x55U, 0x01U) == (COMM | NOISE));
    SetUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x54U, 0x01U) == (COMM | NOISE));
    SetUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x55U, 0x00U) == (COMM | NOISE));

    /* Less than three bytes can still become a header */
    SetUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x55U) == 0U);
}

static void Receive_FindsPacketAfterNoise(void)
{
    static const uint8_t header[] = {0xAAU, 0x55U, 0xAAU, 0xAAU, 0x55U};
    static const uint8_t other[] = {0x55U, 0x01U, 0x00U, 0x55U, 0xFFU};
    uint8_t noise;
    size_t length;

    /* Every length of noise, also noise that looks like the start of a header */
    for (length = 1U; length <= sizeof(header); length++)
    {
        SetUpAndInit();
        UartSim_Arrive(UART_CHANNEL_0, header, length);
        CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (VALID | COMM | NOISE));
        SetUpAndInit();
        UartSim_Arrive(UART_CHANNEL_0, other, length);
        CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (VALID | COMM | NOISE));
        CHECK(DataIs(DATA_3, 3U));
    }

    /* Every value of a single byte */
    noise = 0U;
    do
    {
        SetUpAndInit();
        UartSim_Arrive(UART_CHANNEL_0, &noise, 1U);
        CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (VALID | COMM | NOISE));
        noise++;
    } while (noise != 0U);
}

static void Receive_FindsHeaderWithRepeatedBytes(void)
{
    static const uint8_t packet[] = {0xAAU, 0xAAU, 0x55U, 0x00U, 0x03U, 0x11U, 0x22U, 0x33U, 0xF6U, 0x04U, 0x70U, 0xD6U};

    SetUp();
    s_config.rxHeader[1] = 0xAAU;
    s_config.rxHeader[2] = 0x55U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(ReceiveBytes(packet, sizeof(packet)) == VALID);
    UartSim_Arrive(UART_CHANNEL_0, packet, 1U);
    CHECK(ReceiveBytes(packet, sizeof(packet)) == (VALID | COMM | NOISE));
    CHECK(DataIs(DATA_3, 3U));
}

static void Receive_ReportsWrongCrc(void)
{
    uint8_t packet[sizeof(PACKET_3)];
    size_t i;

    /* One wrong bit in the data or in the CRC */
    for (i = 5U; i < sizeof(packet); i++)
    {
        SetUpAndInit();
        memcpy(packet, PACKET_3, sizeof(packet));
        packet[i] ^= 0x10U;
        CHECK(ReceiveBytes(packet, sizeof(packet)) == (COMM | CRC));
        CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
        CHECK(s_rxData[0] == CANARY);   /* Wrong data is never written to rxData */
        CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    }
}

static void Receive_NeverAcceptsPacketWithWrongBit(void)
{
    uint8_t packet[sizeof(PACKET_3)];
    size_t bit;
    unsigned int call;

    for (bit = 0U; bit < (8U * sizeof(packet)); bit++)
    {
        SetUpAndInit();
        memcpy(packet, PACKET_3, sizeof(packet));
        packet[bit / 8U] ^= (uint8_t)(1U << (bit % 8U));
        UartSim_Arrive(UART_CHANNEL_0, packet, sizeof(packet));
        for (call = 0U; call < 3U; call++)
        {
            CHECK((Receive() & VALID) == 0U);
        }
        CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
    }
}

static void Receive_ReportsHardwareError(void)
{
    size_t position;

    /* An error at every position drops the unfinished packet, the next one is received */
    for (position = 0U; position < sizeof(PACKET_3); position++)
    {
        SetUpAndInit();
        UartSim_Arrive(UART_CHANNEL_0, PACKET_3, position);
        UartSim_ArriveError(UART_CHANNEL_0);
        CHECK(Receive() == (COMM | HARDWARE));
        CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    }
}

static void Receive_LimitsHardwareErrorsPerCall(void)
{
    size_t i;

    SetUpAndInit();
    for (i = 0U; i < (READ_LIMIT + 1U); i++)
    {
        UartSim_ArriveError(UART_CHANNEL_0);
    }
    CHECK(Receive() == (COMM | HARDWARE | OVERRUN));
    CHECK(UartSim_Waiting(UART_CHANNEL_0) == 1U);
}

static void Receive_ReportsTimeout(void)
{
    unsigned int call;

    SetUpAndInit();
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(Receive() == 0U);
    }
    for (; call < (3U * TIMEOUT_CALLS); call++)
    {
        CHECK(Receive() == (COMM | TIMEOUT));
    }
    CHECK(s_port.callsWithoutPacket.value == TIMEOUT_CALLS);     /* The counter cannot overflow */

    /* A valid packet ends the timeout and restarts the counter */
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(Receive() == 0U);
    }
    CHECK(Receive() == (COMM | TIMEOUT));
}

static void Receive_TimeoutDropsUnfinishedPacket(void)
{
    unsigned int call;

    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_3, 7U) == 0U);
    for (call = 2U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(Receive() == 0U);
    }
    CHECK(Receive() == (COMM | TIMEOUT));
    CHECK(ReceiveBytes(PACKET_3, 7U) == (COMM | TIMEOUT));
    CHECK(ReceiveBytes(&PACKET_3[7], sizeof(PACKET_3) - 7U) == VALID);

    /* The same again while the timeout is already present */
    for (call = 0U; call < TIMEOUT_CALLS; call++)
    {
        (void)Receive();
    }
    CHECK(ReceiveBytes(PACKET_3, 7U) == (COMM | TIMEOUT));
    for (call = 1U; call < TIMEOUT_CALLS; call++)
    {
        CHECK(Receive() == (COMM | TIMEOUT));
    }
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
}

static void Receive_AcceptsSlowPacketAtAnyTime(void)
{
    unsigned int wait;
    unsigned int call;

    /* The packet takes TIMEOUT_CALLS calls from its header on. It starts before, at and after a timeout. */
    for (wait = 0U; wait <= (3U * TIMEOUT_CALLS); wait++)
    {
        SetUpAndInit();
        for (call = 0U; call < wait; call++)
        {
            (void)Receive();
        }
        (void)ReceiveBytes(PACKET_3, 3U);
        for (call = 2U; call < TIMEOUT_CALLS; call++)
        {
            (void)ReceiveBytes(&PACKET_3[call + 1U], 1U);
        }
        CHECK(ReceiveBytes(&PACKET_3[TIMEOUT_CALLS + 1U], sizeof(PACKET_3) - (TIMEOUT_CALLS + 1U)) == VALID);
    }
}

static void Receive_TimeoutAfterOneCall(void)
{
    SetUp();
    s_config.rxTimeoutCalls = 1U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(Receive() == (COMM | TIMEOUT));
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(Receive() == (COMM | TIMEOUT));
}

static void Receive_TimeoutCanBeSwitchedOff(void)
{
    unsigned int call;

    SetUp();
    s_config.rxTimeoutCalls = 0U;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    for (call = 0U; call < 100U; call++)
    {
        CHECK(Receive() == 0U);
    }

    /* An unfinished packet is kept, however long it takes */
    CHECK(ReceiveBytes(PACKET_3, 7U) == 0U);
    for (call = 0U; call < 100U; call++)
    {
        CHECK(Receive() == 0U);
    }
    CHECK(ReceiveBytes(&PACKET_3[7], sizeof(PACKET_3) - 7U) == VALID);
}

static void Receive_ReportsSeveralErrorsTogether(void)
{
    SetUpAndInit();
    CHECK(RECEIVE(0xAAU, 0x55U, 0x01U, 0x00U, 0x00U, 0x01U, 0x02U, 0x03U) == (COMM | LENGTH | NOISE));
    SetUpAndInit();
    UartSim_ArriveError(UART_CHANNEL_0);
    CHECK(ReceiveBytes(WRONG_CRC, sizeof(WRONG_CRC)) == (COMM | HARDWARE | CRC));
}

static void Receive_RejectsNullArgument(void)
{
    CHECK(SerialPort_Receive(NULL) == SERIAL_PORT_ERROR_NULL_POINTER);
}

/* ------------------------------------------------------------------- Read */

static void ReadData_DeliversEveryPacketOnce(void)
{
    SetUpAndInit();
    CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(DataIs(DATA_3, 3U));          /* Reads two times, there must be no data the second time */

    /* Data that was not read stays when nothing or something wrong arrives */
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(Receive() == 0U);
    CHECK(ReceiveBytes(WRONG_CRC, sizeof(WRONG_CRC)) == (COMM | CRC));
    CHECK(DataIs(DATA_3, 3U));
}

static void ReadData_RejectsNullArguments(void)
{
    uint8_t data[LONGEST_DATA];
    uint16_t length = 0U;

    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(SerialPort_ReadData(NULL, data, sizeof(data), &length) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(SerialPort_ReadData(&s_port, NULL, sizeof(data), &length) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(SerialPort_ReadData(&s_port, data, sizeof(data), NULL) == SERIAL_PORT_ERROR_NULL_POINTER);
    CHECK(DataIs(DATA_3, 3U));
}

static void ReadData_ChecksDestinationSize(void)
{
    uint8_t data[3] = {CANARY, CANARY, CANARY};
    uint16_t length = 0xEEEEU;

    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
    CHECK(SerialPort_ReadData(&s_port, data, 2U, &length) == SERIAL_PORT_ERROR_READ_SIZE);
    CHECK(SerialPort_ReadData(&s_port, data, 0U, &length) == SERIAL_PORT_ERROR_READ_SIZE);
    CHECK((data[0] == CANARY) && (length == 0xEEEEU));

    /* The data can still be read */
    CHECK(SerialPort_ReadData(&s_port, data, 3U, &length) == SERIAL_PORT_OK);
    CHECK((length == 3U) && (memcmp(data, DATA_3, 3U) == 0));
}

/* ------------------------------------------------- Single bit errors (SEU) */

static unsigned int CountBits(unsigned int value)
{
    unsigned int count = 0U;

    for (; value != 0U; value >>= 1U)
    {
        count += value & 1U;
    }
    return count;
}

static void Seu_ValuesDifferInManyBits(void)
{
    unsigned int status;

    CHECK((SERIAL_PORT_TRUE ^ SERIAL_PORT_FALSE) == 0xFFFFU);
    CHECK(CountBits((unsigned int)SERIAL_PORT_RX_EMPTY ^ (unsigned int)SERIAL_PORT_RX_BYTE) == 8U);
    CHECK(CountBits((unsigned int)SERIAL_PORT_RX_EMPTY ^ (unsigned int)SERIAL_PORT_RX_ERROR) == 8U);
    CHECK(CountBits((unsigned int)SERIAL_PORT_RX_BYTE ^ (unsigned int)SERIAL_PORT_RX_ERROR) == 8U);
    for (status = (unsigned int)SERIAL_PORT_NO_DATA; status <= (unsigned int)SERIAL_PORT_ERROR_DATA_CORRUPTED; status++)
    {
        CHECK(CountBits(status ^ (unsigned int)SERIAL_PORT_OK) >= 6U);
    }
}

static void Seu_AddressOfTheSettings(void)
{
    static const size_t copies[] = {offsetof(SerialPort_t, config), offsetof(SerialPort_t, configMirror1),
                                    offsetof(SerialPort_t, configMirror2)};
    static SerialPort_Config_t others[2];
    size_t copy;
    size_t bit;

    /* One wrong copy: everything works, the error is reported once and repaired */
    for (copy = 0U; copy < COUNT_OF(copies); copy++)
    {
        for (bit = 0U; bit < (8U * sizeof(s_port.config)); bit++)
        {
            SetUpAndInit();
            CHECK(ReceiveBytes(PACKET_3, 7U) == 0U);
            FlipBit(&s_port, (8U * copies[copy]) + bit);
            CHECK(SerialPort_Send(&s_port, DATA_3, 3U) == SERIAL_PORT_OK);
            CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
            CHECK(ReceiveBytes(&PACKET_3[7], sizeof(PACKET_3) - 7U) == (VALID | COMM | STATE));
            CHECK(DataIs(DATA_3, 3U));
            CHECK((s_port.config == &s_config) && (s_port.configMirror1 == &s_config) && (s_port.configMirror2 == &s_config));
            CHECK(Receive() == 0U);
        }
    }

    /* Three different copies: nobody knows the right one, the object cannot be used */
    SetUpAndInit();
    UartSim_Arrive(UART_CHANNEL_0, PACKET_3, sizeof(PACKET_3));
    s_port.config        = &others[0];
    s_port.configMirror1 = &others[1];
    CHECK(SerialPort_Send(&s_port, DATA_3, 3U) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(SerialPort_Receive(&s_port) == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK(Flags(&s_port) == (COMM | STATE));
    CHECK(ReadStatus() == SERIAL_PORT_ERROR_NOT_INITIALIZED);
    CHECK((UartSim_WriteCount(UART_CHANNEL_0) == 0U) && (UartSim_Waiting(UART_CHANNEL_0) == sizeof(PACKET_3)));
}

static void Seu_VariablesOfTheReceiver(void)
{
    const size_t first = 8U * offsetof(SerialPort_t, state);
    const size_t end   = 8U * offsetof(SerialPort_t, unreadLength);
    size_t bit;

    /* The data of a packet has not been read, and half of the next packet has arrived */
    CHECK((end - first) == (8U * 5U * sizeof(SerialPort_Variable_t)));
    for (bit = first; bit < end; bit++)
    {
        SetUpAndInit();
        CHECK(ReceiveBytes(PACKET_1, sizeof(PACKET_1)) == VALID);
        CHECK(ReceiveBytes(PACKET_3, 7U) == 0U);
        FlipBit(&s_port, bit);

        /* Only the packet that is arriving is dropped, its rest is noise */
        CHECK(ReceiveBytes(&PACKET_3[7], sizeof(PACKET_3) - 7U) == (COMM | STATE | NOISE));
        CHECK(DataIs(DATA_1, 1U));
        CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (VALID | COMM | NOISE));
        CHECK(DataIs(DATA_3, 3U));

        /* The error is also found if nothing arrives */
        FlipBit(&s_port, bit);
        CHECK(Receive() == (COMM | STATE));
        CHECK(Receive() == 0U);
    }
}

static void Seu_LengthOfTheData(void)
{
    size_t bit;

    /* All bits of the value and of the mirror */
    for (bit = 0U; bit < (8U * sizeof(SerialPort_Variable_t)); bit++)
    {
        SetUpAndInit();
        CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
        FlipBit(&s_port, (8U * offsetof(SerialPort_t, unreadLength)) + bit);
        CHECK(ReadStatus() == SERIAL_PORT_ERROR_DATA_CORRUPTED);
        CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);

        /* Data that was read already is not delivered again */
        CHECK(ReceiveBytes(PACKET_1, sizeof(PACKET_1)) == VALID);
        CHECK(DataIs(DATA_1, 1U));
        FlipBit(&s_port, (8U * offsetof(SerialPort_t, unreadLength)) + bit);
        CHECK(ReadStatus() == SERIAL_PORT_ERROR_DATA_CORRUPTED);
        CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
    }
}

static void Seu_ReceivedData(void)
{
    uint8_t *const copies[] = {s_rxData, s_rxDataMirror};
    size_t copy;
    size_t bit;

    for (copy = 0U; copy < COUNT_OF(copies); copy++)
    {
        for (bit = 0U; bit < (8U * sizeof(DATA_3)); bit++)
        {
            SetUpAndInit();
            CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
            CHECK((s_rxData[bit / 8U] ^ s_rxDataMirror[bit / 8U]) == 0xFFU);
            FlipBit(copies[copy], bit);
            CHECK(ReadStatus() == SERIAL_PORT_ERROR_DATA_CORRUPTED);
            CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
            CHECK(ReceiveBytes(PACKET_1, sizeof(PACKET_1)) == VALID);
            CHECK(DataIs(DATA_1, 1U));
        }
    }
}

static uint32_t FieldOf(const uint8_t *packet, size_t offset)
{
    return ((uint32_t)packet[offset] << 24U) | ((uint32_t)packet[offset + 1U] << 16U) |
           ((uint32_t)packet[offset + 2U] << 8U) | (uint32_t)packet[offset + 3U];
}

static void Seu_PacketThatChangesWhileItIsSent(void)
{
    const uint8_t *sent;
    size_t length;
    size_t i;

    /* The data is in txBuffer itself, so that writing the packet changes the data. This is the same as a bit error in
       front of the calculation of the CRC: a packet with other data must not get a CRC that fits to it. */
    SetUpAndInit();
    for (i = 0U; i < (sizeof(s_txBuffer) - 1U); i++)
    {
        s_txBuffer[i] = (uint8_t)i;
    }
    CHECK(SerialPort_Send(&s_port, &s_txBuffer[6], 3U) == SERIAL_PORT_OK);
    sent = UartSim_LastWrite(UART_CHANNEL_0, &length);
    CHECK((length == 12U) && (sent[5] == 7U));
    CHECK(SerialPortConfig_CalculateCrc(SERIAL_PORT_ID_UART0, sent, 8U) != FieldOf(sent, 8U));
}

static void Seu_PacketThatChangesWhileItIsCopied(void)
{
    /* rxData begins in rxBuffer directly behind the short packet. Copying the data of the long packet changes its CRC.
       This is the same as a bit error between the CRC check and the copy: rxData and its mirror are equal, but nobody
       knows if they are right. */
    SetUp();
    s_config.rxData = &s_rxBuffer[sizeof(PACKET_1)];
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (COMM | STATE));
    CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);

    /* The data of the valid packet before it was already replaced, so there is no valid data any more */
    UartSim_Arrive(UART_CHANNEL_0, PACKET_1, sizeof(PACKET_1));
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (COMM | OVERRUN | STATE));
    CHECK(ReadStatus() == SERIAL_PORT_NO_DATA);
    CHECK(ReceiveBytes(PACKET_1, sizeof(PACKET_1)) == VALID);
    CHECK(DataIs(DATA_1, 1U));
}

/* Writes a wrong value to a variable and also to its mirror, so that comparing them does not help */
static void Overwrite(SerialPort_Variable_t *variable, uint32_t value)
{
    variable->value  = value;
    variable->mirror = ~value;
}

static void Seu_OverwrittenVariables(void)
{
    static const uint32_t wrongCounts[] = {LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE, 0x80000000U, 0xFFFFFFFFU};
    static const uint8_t bytes[LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE] = {0U};
    size_t i;

    /* A position behind rxBuffer */
    for (i = 0U; i < COUNT_OF(wrongCounts); i++)
    {
        SetUpAndInit();
        Overwrite(&s_port.count, wrongCounts[i]);
        CHECK(RECEIVE(0x00U) == (COMM | STATE));
        CheckGuards();
        CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
        CHECK(DataIs(DATA_3, 3U));
    }

    /* A length with which the packet does not fit into rxBuffer. The first byte behind the end is dropped, the next
       three are noise. */
    SetUpAndInit();
    CHECK(ReceiveBytes(PACKET_3, 8U) == 0U);
    Overwrite(&s_port.length, LONGEST_DATA + 1U);
    CHECK(ReceiveBytes(bytes, LONGEST_DATA + SERIAL_PORT_OVERHEAD_SIZE - 8U) == 0U);
    CHECK(ReceiveBytes(bytes, 4U) == (COMM | STATE | NOISE));
    CheckGuards();
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == (VALID | COMM | NOISE));
    CHECK(DataIs(DATA_3, 3U));

    /* A state that does not exist */
    SetUpAndInit();
    Overwrite(&s_port.state, 0U);
    CHECK(RECEIVE(0x00U) == (COMM | STATE));
    CHECK(ReceiveBytes(PACKET_3, sizeof(PACKET_3)) == VALID);
}

/* Four packets with three data bytes each: 10 11 12, 20 21 22, 30 31 32, 40 41 42 */
#define STREAM_PACKETS 4U
#define STREAM_DATA    3U
#define STREAM_PACKET  (STREAM_DATA + SERIAL_PORT_OVERHEAD_SIZE)
#define STREAM_SIZE    (STREAM_PACKETS * STREAM_PACKET)

static uint8_t s_stream[STREAM_SIZE];

static void SetUpStream(void)
{
    uint8_t data[STREAM_DATA];
    size_t length;
    size_t packet;
    size_t i;

    SetUp();
    s_config.txHeader[2] = s_config.rxHeader[2];
    s_config.rxTimeoutCalls = 2U * STREAM_SIZE;
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    for (packet = 0U; packet < STREAM_PACKETS; packet++)
    {
        for (i = 0U; i < STREAM_DATA; i++)
        {
            data[i] = (uint8_t)((16U * (packet + 1U)) + i);
        }
        CHECK(SerialPort_Send(&s_port, data, STREAM_DATA) == SERIAL_PORT_OK);
        memcpy(&s_stream[packet * STREAM_PACKET], UartSim_LastWrite(UART_CHANNEL_0, &length), STREAM_PACKET);
    }
}

/* Prepares the port for the stream once more. The settings are the ones of SetUpStream(). */
static void RestartStream(void)
{
    UartSim_Reset();
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
}

/* The memory that belongs to a port */
static const struct { void *address; size_t size; } PORT_MEMORY[] =
{
    {&s_port, sizeof(s_port)},
    {s_txBuffer, sizeof(s_txBuffer) - 1U},
    {s_rxBuffer, sizeof(s_rxBuffer) - 1U},
    {s_rxData, sizeof(s_rxData) - 1U},
    {s_rxDataMirror, sizeof(s_rxDataMirror) - 1U}
};

/* Reads the data. If there is any, it has to be the data of a packet of the stream. Returns the number of the packet. */
static size_t ReadStreamPacket(bool *isErrorReported)
{
    /* The flag never promises data that is not there */
    const bool isDataPromised = (s_port.flags.dataValid == SERIAL_PORT_TRUE);
    uint8_t data[LONGEST_DATA];
    uint16_t length = 0U;
    size_t packet = STREAM_PACKETS;
    const SerialPort_Status_t status = SerialPort_ReadData(&s_port, data, sizeof(data), &length);

    if (status == SERIAL_PORT_OK)
    {
        packet = ((size_t)data[0] / 16U) - 1U;
        CHECK((length == STREAM_DATA) && (packet < STREAM_PACKETS));
        CHECK(memcmp(data, &s_stream[(packet * STREAM_PACKET) + 5U], STREAM_DATA) == 0);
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

/* The packets arrive byte by byte. One bit changes at a time, before the bytes are received or before the data is read. */
static void PlayStream(void *memory, size_t bit, size_t position, bool isBeforeRead)
{
    bool isReceived[STREAM_PACKETS + 1U] = {false};
    bool isErrorReported = false;
    size_t packet;
    size_t i;

    RestartStream();
    for (i = 0U; i < STREAM_SIZE; i++)
    {
        if ((i == position) && (!isBeforeRead))
        {
            FlipBit(memory, bit);
        }
        UartSim_Arrive(UART_CHANNEL_0, &s_stream[i], 1U);
        CHECK(SerialPort_Receive(&s_port) == SERIAL_PORT_OK);
        isErrorReported = isErrorReported || (s_port.flags.commError != SERIAL_PORT_FALSE);
        if ((i == position) && isBeforeRead)
        {
            FlipBit(memory, bit);
        }
        packet = ReadStreamPacket(&isErrorReported);

        /* Data only comes directly after the last byte of its packet */
        CHECK((packet == STREAM_PACKETS) || (i == ((packet * STREAM_PACKET) + STREAM_PACKET - 1U)));
        isReceived[packet] = true;
    }

    /* Only the packet that was arriving can be lost, and the loss is reported */
    for (packet = 0U; packet < STREAM_PACKETS; packet++)
    {
        CHECK(isReceived[packet] || (isErrorReported && (packet == (position / STREAM_PACKET))));
    }
}

static void Seu_EveryBitBetweenTheCalls(void)
{
    size_t memory;
    size_t bit;
    size_t position;

    SetUpStream();
    for (memory = 0U; memory < COUNT_OF(PORT_MEMORY); memory++)
    {
        for (bit = 0U; bit < (8U * PORT_MEMORY[memory].size); bit++)
        {
            for (position = 0U; position < STREAM_SIZE; position++)
            {
                PlayStream(PORT_MEMORY[memory].address, bit, position, false);
                PlayStream(PORT_MEMORY[memory].address, bit, position, true);
            }
        }
    }
    CheckGuards();
}

static void        *s_flipMemory;       /* Memory for FlipAtPoll() */
static size_t       s_flipBit;          /* Bit for FlipAtPoll() */
static unsigned int s_flipPoll;         /* Read attempt during which the bit changes, counted from 1 */

static void FlipAtPoll(void)
{
    if (UartSim_PollCount(UART_CHANNEL_0) == s_flipPoll)
    {
        FlipBit(s_flipMemory, s_flipBit);
    }
}

static void Seu_EveryBitDuringACall(void)
{
    const size_t waiting = (STREAM_PACKETS - 1U) * STREAM_PACKET;
    bool isErrorReported;
    size_t memory;
    size_t packet;

    /* Three packets are waiting, and one bit changes at each of the read attempts */
    SetUpStream();
    for (memory = 0U; memory < COUNT_OF(PORT_MEMORY); memory++)
    {
        s_flipMemory = PORT_MEMORY[memory].address;
        for (s_flipBit = 0U; s_flipBit < (8U * PORT_MEMORY[memory].size); s_flipBit++)
        {
            for (s_flipPoll = 1U; s_flipPoll <= (waiting + 1U); s_flipPoll++)
            {
                RestartStream();
                UartSim_SetPollHook(FlipAtPoll);
                UartSim_Arrive(UART_CHANNEL_0, s_stream, waiting);
                CHECK(SerialPort_Receive(&s_port) == SERIAL_PORT_OK);
                CHECK(s_port.flags.overrunError != SERIAL_PORT_FALSE || s_port.flags.stateError != SERIAL_PORT_FALSE);

                /* The last packet, or an error is reported */
                isErrorReported = (s_port.flags.stateError != SERIAL_PORT_FALSE) ||
                                  (s_port.flags.crcError != SERIAL_PORT_FALSE) ||
                                  (s_port.flags.noiseError != SERIAL_PORT_FALSE);
                packet = ReadStreamPacket(&isErrorReported);
                CHECK((packet == (STREAM_PACKETS - 2U)) || isErrorReported);

                /* The next packet always arrives */
                UartSim_SetPollHook(NULL);
                UartSim_Arrive(UART_CHANNEL_0, &s_stream[waiting], STREAM_PACKET);
                CHECK(SerialPort_Receive(&s_port) == SERIAL_PORT_OK);
                CHECK(s_port.flags.dataValid == SERIAL_PORT_TRUE);
                CHECK(ReadStreamPacket(&isErrorReported) == (STREAM_PACKETS - 1U));
            }
        }
    }
    CheckGuards();
}

/* ---------------------------------------------------------- Several ports */

static void Ports_ExampleSettingsWork(void)
{
    static const uint8_t received0[] = {0xAAU, 0x55U, 0x01U, 0x00U, 0x10U, 0x00U, 0x01U, 0x02U, 0x03U, 0x04U, 0x05U, 0x06U, 0x07U,
                                        0x08U, 0x09U, 0x0AU, 0x0BU, 0x0CU, 0x0DU, 0x0EU, 0x0FU, 0x39U, 0x3BU, 0x1EU, 0x2FU};
    static const uint8_t received1[] = {0x10U, 0x20U, 0x30U, 0x10U, 0x00U, 0x70U, 0x71U, 0x72U, 0x73U, 0x74U, 0x75U, 0x76U, 0x77U,
                                        0x78U, 0x79U, 0x7AU, 0x7BU, 0x7CU, 0x7DU, 0x7EU, 0x7FU, 0x3AU, 0x60U, 0x13U, 0x8EU};
    static const uint8_t sent0[] = {0xAAU, 0x55U, 0x02U, 0x00U, 0x02U, 0xC0U, 0xDEU, 0xF1U, 0x21U, 0x65U, 0x89U};
    static const uint8_t sent1[] = {0x10U, 0x20U, 0x31U, 0x02U, 0x00U, 0xC0U, 0xDEU, 0xA6U, 0x37U, 0xC7U, 0x61U};
    static const uint8_t data[] = {0xC0U, 0xDEU};
    static SerialPort_t port[SERIAL_PORT_ID_COUNT];
    const uint8_t *sent;
    size_t length;

    UartSim_Reset();
    CHECK(SerialPort_Init(&port[0], &SerialPortConfig_Table[SERIAL_PORT_ID_UART0]) == SERIAL_PORT_OK);
    CHECK(SerialPort_Init(&port[1], &SerialPortConfig_Table[SERIAL_PORT_ID_UART1]) == SERIAL_PORT_OK);

    /* Each object only uses its own UART, header and buffers */
    CHECK(SerialPort_Send(&port[0], data, 2U) == SERIAL_PORT_OK);
    CHECK(UartSim_WriteCount(UART_CHANNEL_1) == 0U);
    sent = UartSim_LastWrite(UART_CHANNEL_0, &length);
    CHECK((length == sizeof(sent0)) && (memcmp(sent, sent0, sizeof(sent0)) == 0));
    CHECK(SerialPort_Send(&port[1], data, 2U) == SERIAL_PORT_OK);
    CHECK(UartSim_WriteCount(UART_CHANNEL_0) == 1U);
    sent = UartSim_LastWrite(UART_CHANNEL_1, &length);
    CHECK((length == sizeof(sent1)) && (memcmp(sent, sent1, sizeof(sent1)) == 0));

    UartSim_Arrive(UART_CHANNEL_1, received1, sizeof(received1));
    CHECK(SerialPort_Receive(&port[0]) == SERIAL_PORT_OK);
    CHECK(Flags(&port[0]) == 0U);
    CHECK(SerialPort_Receive(&port[1]) == SERIAL_PORT_OK);
    CHECK(Flags(&port[1]) == VALID);
    UartSim_Arrive(UART_CHANNEL_0, received0, sizeof(received0));
    CHECK(SerialPort_Receive(&port[0]) == SERIAL_PORT_OK);
    CHECK(Flags(&port[0]) == VALID);
    CHECK(PortDataIs(&port[0], &received0[5], 16U));
    CHECK(PortDataIs(&port[1], &received1[5], 16U));
}

static void Ports_ExampleSettingsFitTheirBuffers(void)
{
    static const uint8_t data[SERIAL_PORT_UART0_TX_DATA_SIZE + SERIAL_PORT_UART1_TX_DATA_SIZE] = {0U};
    static SerialPort_t port[SERIAL_PORT_ID_COUNT];
    static SerialPort_t sender;
    static uint8_t txBuffer[SERIAL_PORT_UART0_RX_DATA_SIZE + SERIAL_PORT_UART1_RX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE];
    static uint8_t longest[SERIAL_PORT_UART0_RX_DATA_SIZE + SERIAL_PORT_UART1_RX_DATA_SIZE];
    static const uint16_t shortest[SERIAL_PORT_ID_COUNT] = {1U, SERIAL_PORT_UART1_RX_DATA_SIZE};
    SerialPort_Config_t config;
    uint16_t dataLength;
    size_t i;
    const uint8_t *sent;
    unsigned int call;
    size_t length;
    uint8_t id;

    UartSim_Reset();
    CHECK(SerialPort_Init(&port[0], &SerialPortConfig_Table[SERIAL_PORT_ID_UART0]) == SERIAL_PORT_OK);
    CHECK(SerialPort_Init(&port[1], &SerialPortConfig_Table[SERIAL_PORT_ID_UART1]) == SERIAL_PORT_OK);
    CHECK(SerialPort_Send(&port[0], data, SERIAL_PORT_UART0_TX_DATA_SIZE) == SERIAL_PORT_OK);
    CHECK(SerialPort_Send(&port[0], data, SERIAL_PORT_UART0_TX_DATA_SIZE + 1U) == SERIAL_PORT_ERROR_TX_LENGTH);
    CHECK(SerialPort_Send(&port[1], data, SERIAL_PORT_UART1_TX_DATA_SIZE) == SERIAL_PORT_OK);
    CHECK(SerialPort_Send(&port[1], data, SERIAL_PORT_UART1_TX_DATA_SIZE + 1U) == SERIAL_PORT_ERROR_TX_LENGTH);

    /* Shortest and longest packet, sent by an object with the receive header. The UART has the number of the port. */
    memset(longest, 0x5A, sizeof(longest));
    for (id = 0U; id < SERIAL_PORT_ID_COUNT; id++)
    {
        config = SerialPortConfig_Table[id];
        memcpy(config.txHeader, config.rxHeader, sizeof(config.txHeader));
        config.txBuffer = txBuffer;
        config.txBufferSize = sizeof(txBuffer);
        CHECK(SerialPort_Init(&sender, &config) == SERIAL_PORT_OK);
        for (i = 0U; i < 2U; i++)
        {
            dataLength = (i == 0U) ? shortest[id] : config.rxLengthMax;
            CHECK(SerialPort_Send(&sender, longest, dataLength) == SERIAL_PORT_OK);
            sent = UartSim_LastWrite(id, &length);
            UartSim_Arrive(id, sent, length);
            CHECK(SerialPort_Receive(&port[id]) == SERIAL_PORT_OK);
            CHECK(Flags(&port[id]) == VALID);
            CHECK(PortDataIs(&port[id], longest, dataLength));
        }

        /* One call reads everything that the UART driver can store, and sees that nothing is left */
        CHECK(config.rxReadLimit == (UART_RX_BUFFER_SIZE + 1U));
    }

    /* Only UART0 is monitored for a timeout */
    for (call = 1U; call < SerialPortConfig_Table[SERIAL_PORT_ID_UART0].rxTimeoutCalls; call++)
    {
        CHECK((SerialPort_Receive(&port[0]) == SERIAL_PORT_OK) && (Flags(&port[0]) == 0U));
        CHECK((SerialPort_Receive(&port[1]) == SERIAL_PORT_OK) && (Flags(&port[1]) == 0U));
    }
    CHECK((SerialPort_Receive(&port[0]) == SERIAL_PORT_OK) && (Flags(&port[0]) == (COMM | TIMEOUT)));
    CHECK((SerialPort_Receive(&port[1]) == SERIAL_PORT_OK) && (Flags(&port[1]) == 0U));
}

static void Ports_LongPacket(void)
{
    /* 260 data bytes: both bytes of the length field are used */
    static uint8_t data[260];
    static uint8_t tx[260U + SERIAL_PORT_OVERHEAD_SIZE];
    static uint8_t rx[260U + SERIAL_PORT_OVERHEAD_SIZE];
    static uint8_t received[260];
    static uint8_t receivedMirror[260];
    static const uint8_t crc[] = {0x9DU, 0xFFU, 0x47U, 0x74U};
    const uint8_t *sent;
    size_t length;
    size_t i;

    for (i = 0U; i < sizeof(data); i++)
    {
        data[i] = (uint8_t)(i & 0xFFU);
    }
    SetUp();
    s_config.byteOrder = SERIAL_PORT_LSB_FIRST;
    s_config.txBuffer = tx;
    s_config.txBufferSize = sizeof(tx);
    s_config.rxHeader[2] = 0x02U;       /* Receives what it sends */
    s_config.rxLengthMax = 260U;
    s_config.rxBuffer = rx;
    s_config.rxBufferSize = sizeof(rx);
    s_config.rxData = received;
    s_config.rxDataMirror = receivedMirror;
    s_config.rxDataSize = sizeof(received);
    s_config.rxReadLimit = 2U * sizeof(rx);
    CHECK(SerialPort_Init(&s_port, &s_config) == SERIAL_PORT_OK);
    CHECK(SerialPort_Send(&s_port, data, 260U) == SERIAL_PORT_OK);
    sent = UartSim_LastWrite(UART_CHANNEL_0, &length);
    CHECK(length == sizeof(tx));
    CHECK((sent[3] == 0x04U) && (sent[4] == 0x01U));
    CHECK(memcmp(&sent[265], crc, sizeof(crc)) == 0);
    CHECK(ReceiveBytes(sent, length) == VALID);
    CHECK(DataIs(data, 260U));
}

/* --------------------------------------------------- serial_port_config.c */

static void Config_UnknownIdIsReported(void)
{
    uint8_t data = CANARY;

    UartSim_Reset();
    UartSim_Arrive(UART_CHANNEL_0, DATA_3, sizeof(DATA_3));
    CHECK(SerialPortConfig_Send(SERIAL_PORT_ID_COUNT, DATA_3, 3U) == SERIAL_PORT_FALSE);
    CHECK(SerialPortConfig_Receive(SERIAL_PORT_ID_COUNT, &data) == SERIAL_PORT_RX_ERROR);
    CHECK(data == CANARY);
    CHECK(UartSim_WriteCount(UART_CHANNEL_0) == 0U);
    CHECK(UartSim_Waiting(UART_CHANNEL_0) == sizeof(DATA_3));
}

static void Config_ReceiveReportsResult(void)
{
    uint8_t data = CANARY;

    UartSim_Reset();
    CHECK(SerialPortConfig_Receive(SERIAL_PORT_ID_UART0, &data) == SERIAL_PORT_RX_EMPTY);
    CHECK(data == CANARY);
    UartSim_ArriveError(UART_CHANNEL_0);
    UartSim_Arrive(UART_CHANNEL_0, DATA_3, 1U);
    CHECK(SerialPortConfig_Receive(SERIAL_PORT_ID_UART0, &data) == SERIAL_PORT_RX_ERROR);
    CHECK(data == CANARY);
    CHECK(SerialPortConfig_Receive(SERIAL_PORT_ID_UART0, &data) == SERIAL_PORT_RX_BYTE);
    CHECK(data == 0x11U);
}

static void Config_CrcIsCrc32(void)
{
    /* Check value of CRC-32 (IEEE 802.3) */
    CHECK(SerialPortConfig_CalculateCrc(SERIAL_PORT_ID_UART0, (const uint8_t *)"123456789", 9U) == 0xCBF43926U);
    CHECK(SerialPortConfig_CalculateCrc(SERIAL_PORT_ID_UART1, (const uint8_t *)"123456789", 9U) == 0xCBF43926U);
    CHECK(SerialPortConfig_CalculateCrc(SERIAL_PORT_ID_UART0, (const uint8_t *)"", 1U) == 0xD202EF8DU);
    CHECK(SerialPortConfig_CalculateCrc(SERIAL_PORT_ID_UART0, (const uint8_t *)"", 0U) == 0U);
}

/* ------------------------------------------------------------------- main */

typedef struct
{
    void (*run)(void);
    const char *name;
    const char *requirements;
} Test_t;

#define TEST(function, requirements) {function, #function, requirements}

static const Test_t TESTS[] =
{
    TEST(Init_AcceptsValidSettings, "SP-05"),
    TEST(Init_AcceptsLimits, "SP-08, SP-11, SP-12, SP-13, SP-14, SP-36"),
    TEST(Init_DiscardsUnfinishedPacket, "SP-05"),
    TEST(Init_DiscardsUnreadData, "SP-05"),
    TEST(Init_RestartsTimeout, "SP-05"),
    TEST(Init_RejectsNullArguments, "SP-06"),
    TEST(Init_RejectsNullBuffers, "SP-07"),
    TEST(Init_RejectsUnknownId, "SP-08"),
    TEST(Init_RejectsSharedBuffers, "SP-09"),
    TEST(Init_RejectsUnknownByteOrder, "SP-10"),
    TEST(Init_RejectsSmallTxBuffer, "SP-11"),
    TEST(Init_RejectsWrongLengthRange, "SP-12"),
    TEST(Init_RejectsSmallRxBuffer, "SP-13"),
    TEST(Init_RejectsSmallRxData, "SP-14"),
    TEST(Init_RejectsSmallReadLimit, "SP-36"),
    TEST(Init_FailureDisablesObject, "SP-15"),
    TEST(Send_BuildsPacketMsbFirst, "SP-01, SP-02, SP-03, SP-04, SP-16"),
    TEST(Send_BuildsPacketLsbFirst, "SP-03, SP-04"),
    TEST(Send_RejectsNullArguments, "SP-17"),
    TEST(Send_ChecksLength, "SP-18"),
    TEST(Send_ReportsHardwareError, "SP-19"),
    TEST(Receive_DeliversPacketMsbFirst, "SP-01, SP-02, SP-03, SP-04, SP-27, SP-39"),
    TEST(Receive_DeliversPacketLsbFirst, "SP-03, SP-27"),
    TEST(Receive_AcceptsPacketInPieces, "SP-23, SP-27"),
    TEST(Receive_ClearsFlagsOfLastCall, "SP-21"),
    TEST(Receive_KeepsLastOfSeveralPackets, "SP-22, SP-31, SP-37"),
    TEST(Receive_KeepsLastValidPacketNextToDamagedOnes, "SP-26, SP-37"),
    TEST(Receive_StopsWhenNoByteIsWaiting, "SP-22"),
    TEST(Receive_LimitsBytesPerCall, "SP-22, SP-38"),
    TEST(Receive_AcceptsLengthLimits, "SP-25, SP-27"),
    TEST(Receive_ReportsWrongLength, "SP-25, SP-31"),
    TEST(Receive_ReportsWrongLengthOfFixedSizePacket, "SP-25"),
    TEST(Receive_ReportsNoise, "SP-24, SP-31"),
    TEST(Receive_FindsPacketAfterNoise, "SP-24"),
    TEST(Receive_FindsHeaderWithRepeatedBytes, "SP-24"),
    TEST(Receive_ReportsWrongCrc, "SP-26, SP-31"),
    TEST(Receive_NeverAcceptsPacketWithWrongBit, "SP-24, SP-25, SP-26"),
    TEST(Receive_ReportsHardwareError, "SP-28, SP-31"),
    TEST(Receive_LimitsHardwareErrorsPerCall, "SP-22, SP-28, SP-38"),
    TEST(Receive_ReportsTimeout, "SP-29, SP-31"),
    TEST(Receive_TimeoutAfterOneCall, "SP-29"),
    TEST(Receive_TimeoutDropsUnfinishedPacket, "SP-35"),
    TEST(Receive_AcceptsSlowPacketAtAnyTime, "SP-35"),
    TEST(Receive_TimeoutCanBeSwitchedOff, "SP-29, SP-35"),
    TEST(Receive_ReportsSeveralErrorsTogether, "SP-31"),
    TEST(Receive_RejectsNullArgument, "SP-20"),
    TEST(ReadData_DeliversEveryPacketOnce, "SP-39, SP-41"),
    TEST(ReadData_RejectsNullArguments, "SP-40"),
    TEST(ReadData_ChecksDestinationSize, "SP-41"),
    TEST(Seu_ValuesDifferInManyBits, "SP-42"),
    TEST(Seu_AddressOfTheSettings, "SP-15, SP-31, SP-43"),
    TEST(Seu_VariablesOfTheReceiver, "SP-44"),
    TEST(Seu_LengthOfTheData, "SP-45"),
    TEST(Seu_ReceivedData, "SP-45"),
    TEST(Seu_PacketThatChangesWhileItIsSent, "SP-46"),
    TEST(Seu_PacketThatChangesWhileItIsCopied, "SP-47"),
    TEST(Seu_OverwrittenVariables, "SP-30"),
    TEST(Seu_EveryBitBetweenTheCalls, "SP-42, SP-43, SP-44, SP-45"),
    TEST(Seu_EveryBitDuringACall, "SP-42, SP-43, SP-44, SP-45"),
    TEST(Ports_ExampleSettingsWork, "SP-01, SP-16, SP-32"),
    TEST(Ports_ExampleSettingsFitTheirBuffers, "SP-18, SP-27, SP-32"),
    TEST(Ports_LongPacket, "SP-02, SP-03, SP-27"),
    TEST(Config_UnknownIdIsReported, "SP-32"),
    TEST(Config_ReceiveReportsResult, "SP-33"),
    TEST(Config_CrcIsCrc32, "SP-34")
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
