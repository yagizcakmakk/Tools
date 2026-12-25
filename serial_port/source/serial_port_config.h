/**
 * @file  serial_port_config.h
 * @brief Application dependent part of the serial port packet layer.
 *
 * To be adapted to the application: the port numbers, the data sizes and, in
 * serial_port_config.c, the settings of the ports and the bodies of the three
 * functions. The prototypes stay as they are, because serial_port.c calls them.
 */
#ifndef SERIAL_PORT_CONFIG_H
#define SERIAL_PORT_CONFIG_H

#include "serial_port.h"

/* Port numbers. They are also the index into SerialPortConfig_Table. */
#define SERIAL_PORT_ID_UART0 (0U) /**< Port on UART0 */
#define SERIAL_PORT_ID_UART1 (1U) /**< Port on UART1 */
#define SERIAL_PORT_ID_COUNT (2U) /**< Number of ports */

#define SERIAL_PORT_UART0_TX_DATA_SIZE (64U) /**< Longest data to send with UART0 in bytes */
#define SERIAL_PORT_UART0_RX_DATA_SIZE (64U) /**< Longest data to receive with UART0 in bytes */
#define SERIAL_PORT_UART1_TX_DATA_SIZE (32U) /**< Longest data to send with UART1 in bytes */
#define SERIAL_PORT_UART1_RX_DATA_SIZE (16U) /**< Longest data to receive with UART1 in bytes */

/** Settings of all ports for SerialPort_Init() */
extern const SerialPort_Config_t SerialPortConfig_Table[SERIAL_PORT_ID_COUNT];

/**
 * @brief Sends bytes with the UART that belongs to the port.
 *
 * serial_port.c overwrites the bytes with the next packet. If the driver sends
 * in the background (interrupt, DMA), it has to copy them before it returns.
 *
 * @param[in] id      Port number @range 0 .. SERIAL_PORT_ID_COUNT - 1
 * @param[in] data    Bytes to send @range not NULL
 * @param[in] length  Number of bytes
 * @return SERIAL_PORT_TRUE if the driver accepted all bytes, otherwise SERIAL_PORT_FALSE
 */
SerialPort_Flag_t SerialPortConfig_Send(SerialPort_Id_t id, const uint8_t *data, uint32_t length);

/**
 * @brief Reads one byte from the UART that belongs to the port. Must not wait for a byte.
 * @param[in]  id    Port number @range 0 .. SERIAL_PORT_ID_COUNT - 1
 * @param[out] data  Received byte, only written if the result is SERIAL_PORT_RX_BYTE @range not NULL
 * @return Whether a byte was read, no byte is waiting or the UART reported an error
 */
SerialPort_RxResult_t SerialPortConfig_Receive(SerialPort_Id_t id, uint8_t *data);

/**
 * @brief Calculates the CRC of a packet.
 * @param[in] id      Port number @range 0 .. SERIAL_PORT_ID_COUNT - 1
 * @param[in] data    First byte of the packet: header, length and data follow each other @range not NULL
 * @param[in] length  Number of bytes in front of the CRC field
 * @return CRC of the bytes
 */
uint32_t SerialPortConfig_CalculateCrc(SerialPort_Id_t id, const uint8_t *data, uint32_t length);

#endif /* SERIAL_PORT_CONFIG_H */
