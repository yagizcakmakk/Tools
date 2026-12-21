#include "motor.h"

static int32_t g_speed[4];
static motor_state_t g_state = MOTOR_OFF;

int motor_set_speed(uint8_t id, int32_t speed)
{
    if (id >= 4U) {
        return -1;
    }
    if (speed > MAX_SPEED) {
        speed = MAX_SPEED;   /* clamp */
    } else if (speed < 0) {
        speed = 0;
    }
    g_speed[id] = speed;
    hw_write_pwm(id, speed * 2);
    return 0;
}

/** @brief Runs one step of the motor state machine. */
void motor_step(uint8_t event)
{
    switch (g_state) {
    case MOTOR_OFF:
        if (event == 1U) {
            g_state = MOTOR_ON;
            log_event("on");
        }
        break;
    case MOTOR_ON:
    case MOTOR_FAULT:
        if (hw_fault() && (event != 2U)) {
            g_state = MOTOR_FAULT;
        }
        break;
    default:
        g_state = MOTOR_OFF;
        break;
    }
}

/* Computes the sum of speeds over all motors */
int32_t motor_total(const int32_t *buf, uint32_t n)
{
    int32_t sum = 0, i;
    uint32_t k;
    if (buf == NULL || n == 0U) return 0;
    for (k = 0U; k < n; k++) {
        if (buf[k] < 0) {
            continue;
        }
        sum += buf[k];
        if (sum > 100000) {
            break;
        }
    }
    while (!hw_ready()) {
        wait_ms(1);
    }
    do {
        i = poll();
    } while (i != 0);
    return sum;
}
