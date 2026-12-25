/**
 * @file  serial_port_config.c
 * @brief Application dependent part of the serial port packet layer.
 *
 * The settings below are an example with two ports for the MIMXRT1170-EVKB.
 * Uart_... are the functions of its UART driver in uart_driver.c. For another
 * target, replace these calls with the functions of its driver.
 */
#include "serial_port_config.h"
#include "uart_driver.h"

#define CRC32_POLYNOMIAL (0xEDB88320U) /* CRC-32 polynomial 0x04C11DB7 with the bit order reversed */
#define CRC32_INITIAL    (0xFFFFFFFFU) /* CRC-32 start value */
#define CRC32_FINAL_XOR  (0xFFFFFFFFU) /* The CRC-32 is inverted at the end */
#define BITS_PER_BYTE    (8U)          /* Number of bits in a byte */

/* More than the UART driver can store. This way one call always reads everything that is waiting. */
#define RX_READ_LIMIT (UART_RX_BUFFER_SIZE + 1U)

static SerialPort_RxResult_t ReadUart(uint8_t channel, uint8_t *data);

static uint8_t          s_uart0TxBuffer[SERIAL_PORT_UART0_TX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet to send */
static uint8_t          s_uart0RxBuffer[SERIAL_PORT_UART0_RX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet being received */
static uint8_t          s_uart0RxData[SERIAL_PORT_UART0_RX_DATA_SIZE];                               /* Data of the last packet */
static volatile uint8_t s_uart0RxDataMirror[SERIAL_PORT_UART0_RX_DATA_SIZE];                         /* Mirror of the data */

static uint8_t          s_uart1TxBuffer[SERIAL_PORT_UART1_TX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet to send */
static uint8_t          s_uart1RxBuffer[SERIAL_PORT_UART1_RX_DATA_SIZE + SERIAL_PORT_OVERHEAD_SIZE]; /* Packet being received */
static uint8_t          s_uart1RxData[SERIAL_PORT_UART1_RX_DATA_SIZE];                               /* Data of the last packet */
static volatile uint8_t s_uart1RxDataMirror[SERIAL_PORT_UART1_RX_DATA_SIZE];                         /* Mirror of the data */

const SerialPort_Config_t SerialPortConfig_Table[SERIAL_PORT_ID_COUNT] =
{
    /* Receives packets with 1 to 64 data bytes, one at least every 50 calls of SerialPort_Receive() */
    [SERIAL_PORT_ID_UART0] =
    {
        .id             = SERIAL_PORT_ID_UART0,
        .byteOrder      = SERIAL_PORT_MSB_FIRST,
        .txHeader       = {0xAAU, 0x55U, 0x02U},
        .txBuffer       = s_uart0TxBuffer,
        .txBufferSize   = (uint32_t)sizeof(s_uart0TxBuffer),
        .rxHeader       = {0xAAU, 0x55U, 0x01U},
        .rxLengthMin    = 1U,
        .rxLengthMax    = SERIAL_PORT_UART0_RX_DATA_SIZE,
        .rxBuffer       = s_uart0RxBuffer,
        .rxBufferSize   = (uint32_t)sizeof(s_uart0RxBuffer),
        .rxData         = s_uart0RxData,
        .rxDataMirror   = s_uart0RxDataMirror,
        .rxDataSize     = (uint32_t)sizeof(s_uart0RxData),
        .rxReadLimit    = RX_READ_LIMIT,
        .rxTimeoutCalls = 50U
    },

    /* Receives packets with exactly 16 data bytes, at any time */
    [SERIAL_PORT_ID_UART1] =
    {
        .id             = SERIAL_PORT_ID_UART1,
        .byteOrder      = SERIAL_PORT_LSB_FIRST,
        .txHeader       = {0x10U, 0x20U, 0x31U},
        .txBuffer       = s_uart1TxBuffer,
        .txBufferSize   = (uint32_t)sizeof(s_uart1TxBuffer),
        .rxHeader       = {0x10U, 0x20U, 0x30U},
        .rxLengthMin    = SERIAL_PORT_UART1_RX_DATA_SIZE,
        .rxLengthMax    = SERIAL_PORT_UART1_RX_DATA_SIZE,
        .rxBuffer       = s_uart1RxBuffer,
        .rxBufferSize   = (uint32_t)sizeof(s_uart1RxBuffer),
        .rxData         = s_uart1RxData,
        .rxDataMirror   = s_uart1RxDataMirror,
        .rxDataSize     = (uint32_t)sizeof(s_uart1RxData),
        .rxReadLimit    = RX_READ_LIMIT,
        .rxTimeoutCalls = 0U
    }
};

SerialPort_Flag_t SerialPortConfig_Send(SerialPort_Id_t id, const uint8_t *data, uint32_t length)
{
    Uart_Flag_t isTaken; /* Result of the UART driver */

    /* SP-32 */
    switch (id)
    {
        case SERIAL_PORT_ID_UART0:
            isTaken = Uart_Write(UART_CHANNEL_0, data, length);
            break;

        case SERIAL_PORT_ID_UART1:
            isTaken = Uart_Write(UART_CHANNEL_1, data, length);
            break;

        default:
            isTaken = UART_FALSE;
            break;
    }

    return (isTaken == UART_TRUE) ? SERIAL_PORT_TRUE : SERIAL_PORT_FALSE;
}

SerialPort_RxResult_t SerialPortConfig_Receive(SerialPort_Id_t id, uint8_t *data)
{
    SerialPort_RxResult_t result; /* Return value */

    /* SP-32 */
    switch (id)
    {
        case SERIAL_PORT_ID_UART0:
            result = ReadUart(UART_CHANNEL_0, data);
            break;

        case SERIAL_PORT_ID_UART1:
            result = ReadUart(UART_CHANNEL_1, data);
            break;

        default:
            result = SERIAL_PORT_RX_ERROR;
            break;
    }

    return result;
}

uint32_t SerialPortConfig_CalculateCrc(SerialPort_Id_t id, const uint8_t *data, uint32_t length)
{
    uint32_t crc = CRC32_INITIAL; /* CRC of the bytes so far */
    uint32_t i;                   /* Index of the byte */
    uint32_t bit;                 /* Number of the bit in the byte */

    (void)id; /* All ports use the same CRC. Select it with id if they differ. */

    /* SP-34: CRC-32 of IEEE 802.3, as used by Ethernet and zip */
    for (i = 0U; i < length; i++)
    {
        crc ^= (uint32_t)data[i];

        for (bit = 0U; bit < BITS_PER_BYTE; bit++)
        {
            if ((crc & 1U) != 0U)
            {
                crc = (crc >> 1U) ^ CRC32_POLYNOMIAL;
            }
            else
            {
                crc >>= 1U;
            }
        }
    }

    return crc ^ CRC32_FINAL_XOR;
}

/**
 * @brief Reads one byte from a UART (SP-33).
 * @param[in]  channel  Channel number of the UART driver @range UART_CHANNEL_0, UART_CHANNEL_1
 * @param[out] data     Received byte, only written if the result is SERIAL_PORT_RX_BYTE @range not NULL
 * @return Whether a byte was read, no byte is waiting or the UART reported an error
 */
static SerialPort_RxResult_t ReadUart(uint8_t channel, uint8_t *data)
{
    SerialPort_RxResult_t result; /* Return value */

    if (Uart_ReadAndClearError(channel) != UART_FALSE)
    {
        result = SERIAL_PORT_RX_ERROR;
    }
    else if (Uart_IsByteWaiting(channel) == UART_TRUE)
    {
        *data  = Uart_ReadByte(channel);
        result = SERIAL_PORT_RX_BYTE;
    }
    else
    {
        result = SERIAL_PORT_RX_EMPTY;
    }

    return result;
}
