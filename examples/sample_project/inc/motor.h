#ifndef MOTOR_H
#define MOTOR_H
#include <stdint.h>

#define MAX_SPEED 1000

typedef enum { MOTOR_OFF = 0, MOTOR_ON, MOTOR_FAULT } motor_state_t;

/**
 * @brief Sets the motor speed.
 * @param[in]  id     Motor index
 * @param[in]  speed  Requested speed (rpm)
 * @return 0 on success, -1 on error
 */
int motor_set_speed(uint8_t id, int32_t speed);

#endif
