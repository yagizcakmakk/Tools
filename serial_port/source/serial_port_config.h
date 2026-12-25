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

/* Port numbers. They are also the index into serialPortConfigTable. */
#define SERIAL_PORT_ID_UART0 (0U) /**< Port on UART0 */
#define SERIAL_PORT_ID_UART1 (1U) /**< Port on UART1 */
#define SERIAL_PORT_ID_COUNT (2U) /**< Number of ports */

#define SERIAL_PORT_UART0_TX_DATA_SIZE (64U) /**< Longest data to send with UART0 in bytes */
#define SERIAL_PORT_UART0_RX_DATA_SIZE (64U) /**< Longest data to receive with UART0 in bytes */
#define SERIAL_PORT_UART1_TX_DATA_SIZE (32U) /**< Longest data to send with UART1 in bytes */
#define SERIAL_PORT_UART1_RX_DATA_SIZE (16U) /**< Longest data to receive with UART1 in bytes */

/**
 * Largest of the four sizes above. serialPortInit() accepts no larger data, so this is the upper limit of all
 * loops over the data. The time limit of 50 us per call has to be checked again if it is raised.
 */
#define SERIAL_PORT_DATA_SIZE_MAX (64U)

/**
 * Most bytes and errors that one serialPortReceive() call handles. The limit bounds the time of the call. It has to
 * be larger than the number of bytes that arrive between two calls: 116 bytes in 10 ms at 115200 baud.
 */
#define SERIAL_PORT_READ_LIMIT (128U)

#define SERIAL_PORT_BYTE_MAX (0x00FFU) /**< Events up to this value are received bytes, all others are errors */

/** Settings of all ports for serialPortInit() */
extern const serialPortConfig_t serialPortConfigTable[SERIAL_PORT_ID_COUNT];

/**
 * @brief Sends bytes with the UART that belongs to the port.
 *
 * serial_port.c overwrites the bytes with the next packet. If the driver sends
 * in the background (interrupt, DMA), it has to copy them before it returns.
 *
 * @param[in] id      Port number @range 0 .. SERIAL_PORT_ID_COUNT - 1
 * @param[in] data    Bytes to send @range not NULL
 * @param[in] length  Number of bytes @range 10 .. SERIAL_PORT_DATA_SIZE_MAX + 9
 * @return SERIAL_PORT_TRUE if the driver accepted all bytes, otherwise SERIAL_PORT_FALSE
 */
serialPortFlag_t serialPortConfigSend(serialPortId_t id, const uint8_t *data, uint32_t length);

/**
 * @brief Reads all bytes that are waiting in the UART of the port, but not more than SERIAL_PORT_READ_LIMIT.
 *
 * Must not wait for bytes. Bytes that do not fit have to stay in the driver.
 *
 * @param[in]  id      Port number @range 0 .. SERIAL_PORT_ID_COUNT - 1
 * @param[out] events  Receives the bytes in the order in which they arrived. A value above SERIAL_PORT_BYTE_MAX
 *                     means that the UART reported an error at this point @range not NULL
 * @return Number of events @range 0 .. SERIAL_PORT_READ_LIMIT
 */
uint32_t serialPortConfigReceive(serialPortId_t id, uint16_t events[SERIAL_PORT_READ_LIMIT]);

/**
 * @brief Adds bytes to the CRC of a packet.
 *
 * The CRC of a packet can be calculated in one call or in several calls, each of
 * them continues with the result of the previous one.
 *
 * @param[in] id           Port number @range 0 .. SERIAL_PORT_ID_COUNT - 1
 * @param[in] previousCrc  Result for the bytes in front of these, 0 if there are none
 * @param[in] data         Bytes to add @range not NULL
 * @param[in] length       Number of bytes @range 1 .. SERIAL_PORT_DATA_SIZE_MAX + 5
 * @return CRC of all bytes so far
 */
uint32_t serialPortConfigCalculateCrc(serialPortId_t id, uint32_t previousCrc, const uint8_t *data, uint32_t length);

#endif /* SERIAL_PORT_CONFIG_H */
