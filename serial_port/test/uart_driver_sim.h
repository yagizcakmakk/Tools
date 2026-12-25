/**
 * @file  uart_driver_sim.h
 * @brief Test side of the simulated UART: what arrives, what was sent.
 */
#ifndef UART_DRIVER_SIM_H
#define UART_DRIVER_SIM_H

#include "uart_driver.h"

#include <stddef.h>

/** Empties both channels and lets Uart_Write() succeed. */
void UartSim_Reset(void);

/** Appends bytes to the receive line of a channel. */
void UartSim_Arrive(uint8_t channel, const uint8_t *data, size_t length);

/** Appends a framing/parity/noise/overrun error to the receive line of a channel. */
void UartSim_ArriveError(uint8_t channel);

/** Returns the number of bytes and errors that have not been read yet. */
size_t UartSim_Waiting(uint8_t channel);

/** Returns how often the driver was asked for a byte. */
unsigned int UartSim_PollCount(uint8_t channel);

/** Sets a function that is called whenever the driver is asked for a byte, NULL for none. */
void UartSim_SetPollHook(void (*hook)(void));

/** Sets the return value of Uart_Write(). */
void UartSim_SetWriteResult(Uart_Flag_t result);

/** Returns the bytes of the last Uart_Write() call and their number. */
const uint8_t *UartSim_LastWrite(uint8_t channel, size_t *length);

/** Returns the number of Uart_Write() calls. */
unsigned int UartSim_WriteCount(uint8_t channel);

#endif /* UART_DRIVER_SIM_H */
