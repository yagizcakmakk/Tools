/**
 * @file  timing_test.h
 * @brief Measures on the board how long the functions of the serial port driver take. Not part of the product.
 *
 * Only compiled if the symbol TIMING_TEST is defined. README.md explains how to run it.
 */
#ifndef TIMING_TEST_H
#define TIMING_TEST_H

#include "serial_port.h"

/**
 * @brief Measures all functions again and again, and sends the longest times every second. Does not return.
 *
 * UART1 receives what it sends inside the chip (loopback), no cable is needed.
 *
 * @param[in] reportPort  Initialized port with which the results are sent
 */
void timingTestRun(const serialPort_t *reportPort);

#endif /* TIMING_TEST_H */
