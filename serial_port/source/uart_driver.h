/**
 * @file  uart_driver.h
 * @brief UART driver for the MIMXRT1170-EVKB, 8 data bits, no parity, 1 stop bit.
 *
 * serial_port_config.c sends and receives the bytes of the packets with these
 * functions. For another board, write a driver with the same functions.
 *
 * The driver works with interrupts. Received bytes and errors wait in a buffer
 * in the order in which they occurred, so that an error only affects the packet
 * in which it happened. Bytes to send are copied. UD-xx in the comments is the
 * number of the requirement in docs/design_description.md.
 */
#ifndef UART_DRIVER_H
#define UART_DRIVER_H

#include <stdint.h>

#define UART_CHANNEL_0      (0U)      /**< LPUART1: the USB cable of the debugger, a COM port on the PC */
#define UART_CHANNEL_1      (1U)      /**< LPUART7: connector J25, pin 13 (RX), pin 15 (TX) and pin 14 (ground), 3.3 V */
#define UART_CHANNEL_COUNT  (2U)      /**< Number of channels */

#define UART_RX_BUFFER_SIZE (1024U)   /**< Received bytes and errors that can wait in a channel. Power of 2 */
#define UART_TX_BUFFER_SIZE (1024U)   /**< Bytes to send that can wait in a channel. Power of 2 */

/** Result with the value UART_TRUE or UART_FALSE. Both values are different from 0, so always compare with them. */
typedef uint16_t uartFlag_t;

#define UART_TRUE           (0xAA55U) /**< Yes. All 16 bits differ from UART_FALSE */
#define UART_FALSE          (0x55AAU) /**< No */

/* Received events. One wrong bit never turns UART_EVENT_ERROR into a byte. */
#define UART_EVENT_BYTE_MAX (0x00FFU) /**< Events up to this value are received bytes */
#define UART_EVENT_ERROR    (0x5500U) /**< Bytes were lost or damaged here. All other values above 0x00FF mean the same */

/**
 * @brief Sets up a UART and starts to receive.
 *
 * The clocks and the pins must be set up before. A second call changes the baud
 * rate, bytes that are still waiting are lost.
 *
 * @param[in] channel   Channel number @range 0 .. UART_CHANNEL_COUNT - 1
 * @param[in] baudRate  Baud rate in bit/s @range 1 .. 6000000
 * @return UART_TRUE if the channel is ready, UART_FALSE if it does not exist or cannot reach the baud rate
 */
uartFlag_t uartInit(uint8_t channel, uint32_t baudRate);

/**
 * @brief Copies bytes into the send buffer. They are sent in the background.
 * @param[in] channel  Channel number @range 0 .. UART_CHANNEL_COUNT - 1
 * @param[in] data     Bytes to send @range not NULL
 * @param[in] length   Number of bytes @range 1 .. UART_TX_BUFFER_SIZE
 * @return UART_TRUE if all bytes were taken, UART_FALSE if none was taken: no space, or the channel is not ready
 */
uartFlag_t uartWrite(uint8_t channel, const uint8_t *data, uint32_t length);

/**
 * @brief Reads received bytes and errors, the oldest first. Does not wait.
 *
 * An error stands where bytes were lost or damaged: framing, parity, noise,
 * overrun, buffer full. Events that do not fit into the memory stay in the driver.
 *
 * @param[in]  channel  Channel number @range 0 .. UART_CHANNEL_COUNT - 1
 * @param[out] events   Receives the bytes (up to UART_EVENT_BYTE_MAX) and errors (above) @range not NULL
 * @param[in]  size     Number of events that fit into the memory @range 1 .. UART_RX_BUFFER_SIZE
 * @return Number of events. One error is returned if the channel is not ready @range 0 .. size
 */
uint32_t uartRead(uint8_t channel, uint16_t *events, uint32_t size);

#endif /* UART_DRIVER_H */
