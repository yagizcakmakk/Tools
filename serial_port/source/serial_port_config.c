/**
 * @file  serial_port_config.c
 * @brief Application dependent part of the serial port packet layer.
 *
 * The settings below are an example with two ports for the MIMXRT1170-EVKB.
 * uartWrite() and uartRead() are the functions of its UART driver in
 * uart_driver.c. For another target, replace these calls with the functions of
 * its driver.
 */
#include "serial_port_config.h"
#include "uart_driver.h"

#define CRC_INVERT      (0xFFFFFFFFU) /* CRC-32 is inverted at the start and at the end */
#define CRC_TABLE_SIZE  (16U)         /* One entry for each value of 4 bits */
#define CRC_NIBBLE_MASK (0x0FU)       /* Lower 4 bits */
#define CRC_NIBBLE_BITS (4U)          /* Bits that one step handles */

static uint8_t uart0TxBuffer[SERIAL_PORT_UART0_TX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet to send */
static uint8_t uart0RxBuffer[SERIAL_PORT_UART0_RX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet being received */
static uint8_t uart0RxData[SERIAL_PORT_UART0_RX_DATA_SIZE];                               /* Data of the last packet */

static uint8_t uart1TxBuffer[SERIAL_PORT_UART1_TX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet to send */
static uint8_t uart1RxBuffer[SERIAL_PORT_UART1_RX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet being received */
static uint8_t uart1RxData[SERIAL_PORT_UART1_RX_DATA_SIZE];                               /* Data of the last packet */

const serialPortConfig_t serialPortConfigTable[SERIAL_PORT_ID_COUNT] =
{
    /* Receives packets with 1 to 64 data bytes, one at least every 50 calls of serialPortReceive() */
    [SERIAL_PORT_ID_UART0] =
    {
        .id             = SERIAL_PORT_ID_UART0,
        .byteOrder      = SERIAL_PORT_MSB_FIRST,
        .txHeader       = {0xAAU, 0x55U, 0x02U},
        .txBuffer       = uart0TxBuffer,
        .txBufferSize   = (uint32_t)sizeof(uart0TxBuffer),
        .rxHeader       = {0xAAU, 0x55U, 0x01U},
        .rxLengthMin    = 1U,
        .rxLengthMax    = SERIAL_PORT_UART0_RX_DATA_SIZE,
        .rxBuffer       = uart0RxBuffer,
        .rxBufferSize   = (uint32_t)sizeof(uart0RxBuffer),
        .rxData         = uart0RxData,
        .rxDataSize     = (uint32_t)sizeof(uart0RxData),
        .rxTimeoutCalls = 50U
    },

    /* Receives packets with exactly 16 data bytes, at any time */
    [SERIAL_PORT_ID_UART1] =
    {
        .id             = SERIAL_PORT_ID_UART1,
        .byteOrder      = SERIAL_PORT_LSB_FIRST,
        .txHeader       = {0x10U, 0x20U, 0x31U},
        .txBuffer       = uart1TxBuffer,
        .txBufferSize   = (uint32_t)sizeof(uart1TxBuffer),
        .rxHeader       = {0x10U, 0x20U, 0x30U},
        .rxLengthMin    = SERIAL_PORT_UART1_RX_DATA_SIZE,
        .rxLengthMax    = SERIAL_PORT_UART1_RX_DATA_SIZE,
        .rxBuffer       = uart1RxBuffer,
        .rxBufferSize   = (uint32_t)sizeof(uart1RxBuffer),
        .rxData         = uart1RxData,
        .rxDataSize     = (uint32_t)sizeof(uart1RxData),
        .rxTimeoutCalls = 0U
    }
};

/* UART of each port */
static const uint8_t uartChannel[SERIAL_PORT_ID_COUNT] =
{
    [SERIAL_PORT_ID_UART0] = UART_CHANNEL_0,
    [SERIAL_PORT_ID_UART1] = UART_CHANNEL_1
};

serialPortFlag_t serialPortConfigSend(serialPortId_t id, const uint8_t *data, uint32_t length)
{
    /* SP-32. serialPortInit() has checked the id. */
    return (uartWrite(uartChannel[id], data, length) == UART_TRUE) ? SERIAL_PORT_TRUE : SERIAL_PORT_FALSE;
}

uint32_t serialPortConfigReceive(serialPortId_t id, uint16_t events[SERIAL_PORT_READ_LIMIT])
{
    /* SP-32, SP-33. The events of the driver have the same values. */
    return uartRead(uartChannel[id], events, SERIAL_PORT_READ_LIMIT);
}

uint32_t serialPortConfigCalculateCrc(serialPortId_t id, uint32_t previousCrc, const uint8_t *data, uint32_t length)
{
    /* CRC-32 polynomial 0x04C11DB7 with the bit order reversed, applied to each value of 4 bits */
    static const uint32_t crcTable[CRC_TABLE_SIZE] =
    {
        0x00000000U, 0x1DB71064U, 0x3B6E20C8U, 0x26D930ACU,
        0x76DC4190U, 0x6B6B51F4U, 0x4DB26158U, 0x5005713CU,
        0xEDB88320U, 0xF00F9344U, 0xD6D6A3E8U, 0xCB61B38CU,
        0x9B64C2B0U, 0x86D3D2D4U, 0xA00AE278U, 0xBDBDF21CU
    };

    uint32_t crc = previousCrc ^ CRC_INVERT; /* CRC of the bytes so far */
    uint32_t i;                              /* Index of the byte */

    (void)id; /* All ports use the same CRC. Select it with id if they differ. */

    /* SP-34: CRC-32 of IEEE 802.3, as used by Ethernet and zip */
    for (i = 0U; i < length; i++)
    {
        crc ^= (uint32_t)data[i];
        crc  = (crc >> CRC_NIBBLE_BITS) ^ crcTable[crc & CRC_NIBBLE_MASK];
        crc  = (crc >> CRC_NIBBLE_BITS) ^ crcTable[crc & CRC_NIBBLE_MASK];
    }

    return crc ^ CRC_INVERT;
}
