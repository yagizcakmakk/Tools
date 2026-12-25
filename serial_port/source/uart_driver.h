/**
 * @file  uart_driver.h
 * @brief UART driver for the MIMXRT1170-EVKB, 8 data bits, no parity, 1 stop bit.
 *
 * serial_port_config.c sends and receives the bytes of the packets with these
 * functions. For another board, write a driver with the same functions.
 *
 * The driver works with interrupts. Received bytes and errors wait in a buffer
 * in the order in which they occurred, so that an error only affects the packet
 * in which it happened. Bytes to send are copied. A single bit error in the memory
 * of the driver (SEU) damages one byte at most, and it never stops a channel. UD-xx
 * in the comments is the number of the requirement in README.md.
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
typedef uint16_t Uart_Flag_t;

#define UART_TRUE           (0xAA55U) /**< Yes. All 16 bits differ from UART_FALSE */
#define UART_FALSE          (0x55AAU) /**< No */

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
Uart_Flag_t Uart_Init(uint8_t channel, uint32_t baudRate);

/**
 * @brief Copies bytes into the send buffer. They are sent in the background.
 * @param[in] channel  Channel number @range 0 .. UART_CHANNEL_COUNT - 1
 * @param[in] data     Bytes to send @range not NULL
 * @param[in] length   Number of bytes @range 0 .. UART_TX_BUFFER_SIZE
 * @return UART_TRUE if all bytes were taken, UART_FALSE if none was taken: no space, or the channel is not ready
 */
Uart_Flag_t Uart_Write(uint8_t channel, const uint8_t *data, uint32_t length);

/**
 * @brief Reports whether bytes were lost or damaged at this point, and clears the error.
 * @param[in] channel  Channel number @range 0 .. UART_CHANNEL_COUNT - 1
 * @return UART_TRUE if the oldest event is an error (framing, parity, noise, overrun, buffer full) or if the
 *         channel is not ready, otherwise UART_FALSE
 */
Uart_Flag_t Uart_ReadAndClearError(uint8_t channel);

/**
 * @brief Reports whether a received byte can be read now.
 * @param[in] channel  Channel number @range 0 .. UART_CHANNEL_COUNT - 1
 * @return UART_TRUE if the oldest event is a byte, otherwise UART_FALSE
 */
Uart_Flag_t Uart_IsByteWaiting(uint8_t channel);

/**
 * @brief Reads the oldest received byte.
 * @param[in] channel  Channel number @range 0 .. UART_CHANNEL_COUNT - 1
 * @return Received byte, 0 if Uart_IsByteWaiting() is not UART_TRUE
 */
uint8_t Uart_ReadByte(uint8_t channel);

#endif /* UART_DRIVER_H */
