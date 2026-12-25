/**
 * @file  uart_driver_sim.h
 * @brief Test side of the simulated UART: what arrives, what was sent.
 */
#ifndef UART_DRIVER_SIM_H
#define UART_DRIVER_SIM_H

#include "uart_driver.h"

#include <stddef.h>

/** Empties both channels and lets uartWrite() succeed. */
void uartSimReset(void);

/** Appends bytes to the receive line of a channel. */
void uartSimArrive(uint8_t channel, const uint8_t *data, size_t length);

/** Appends a framing/parity/noise/overrun error to the receive line of a channel. */
void uartSimArriveError(uint8_t channel);

/** Returns the number of bytes and errors that have not been read yet. */
size_t uartSimWaiting(uint8_t channel);

/** Sets a function that is called by uartRead(), NULL for none. */
void uartSimSetReadHook(void (*hook)(void));

/** Sets the return value of uartWrite(). */
void uartSimSetWriteResult(uartFlag_t result);

/** Returns the bytes of the last uartWrite() call and their number. */
const uint8_t *uartSimLastWrite(uint8_t channel, size_t *length);

/** Returns the number of uartWrite() calls. */
unsigned int uartSimWriteCount(uint8_t channel);

#endif /* UART_DRIVER_SIM_H */
