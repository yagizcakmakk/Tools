# LLR Report (Low-Level Requirements) {#llr_report}

Project: sample_project | Date: 2026-12-21 13:55 | Functions: 6 | LLRs: 25

> This report was generated automatically from source code by llrgen. The requirements must be reviewed by engineering and edited where necessary.

## File: `src/ctrl.cpp`

### `Controller::Controller`

*Source: `src/ctrl.cpp:5-5`*

**Description:** *No description in source code.*

**Pseudocode:**

~~~
FUNCTION Controller::Controller(gain: int)
END FUNCTION
~~~

- **LLR-CTRL-CONTROLLER_CONTROLLER-001** (Interface, Lines 5): The `Controller::Controller` function shall accept the parameter `gain` (`int`).

### `Controller::update`

*Source: `src/ctrl.cpp:7-17`*

**Description:** Updates the error

**Pseudocode:**

~~~
FUNCTION Controller::update(samples: const std::vector<int> &)
    FOR EACH s IN samples
        m_err := m_err + (s - m_ref)
    END FOR
    TRY
        CALL apply(m_err * m_gain)
    CATCH const std::exception & e
        m_err := 0
        RETHROW
    END TRY
END FUNCTION
~~~

- **LLR-CTRL-CONTROLLER_UPDATE-001** (Interface, Lines 7): The `Controller::update` function shall accept the parameter `samples` (`const std::vector<int> &`) and shall not return a value.
- **LLR-CTRL-CONTROLLER_UPDATE-002** (Functional, Lines 9): For each element `s` of `samples`, the `Controller::update` function shall add `s - m_ref` to `m_err`.
- **LLR-CTRL-CONTROLLER_UPDATE-003** (Functional, Lines 12): The `Controller::update` function shall call `apply(m_err * m_gain)`.
- **LLR-CTRL-CONTROLLER_UPDATE-004** (Functional, Lines 14-15): When an exception `const std::exception & e` is caught, the `Controller::update` function shall set `m_err` to `0` and rethrow the current exception.

### `Controller2::calc`

*Source: `src/ctrl.cpp:23-26`*

**Description:** *No description in source code.*

**Pseudocode:**

~~~
FUNCTION Controller2::calc(a: int, b: int) RETURNS int
    RETURN a > b ? a : b
END FUNCTION
~~~

- **LLR-CTRL-CONTROLLER2_CALC-001** (Interface, Lines 23): The `Controller2::calc` function shall accept the parameters `a` (`int`) and `b` (`int`) and shall return a value of type `int`.
- **LLR-CTRL-CONTROLLER2_CALC-002** (Functional, Lines 25): The `Controller2::calc` function shall return `a > b ? a : b`.

## File: `src/motor.c`

### `motor_set_speed`

*Source: `src/motor.c:6-19`*

**Description:** Sets the motor speed.

**Pseudocode:**

~~~
FUNCTION motor_set_speed(id: uint8_t, speed: int32_t) RETURNS int
    IF id >= 4U THEN
        RETURN -1
    END IF
    IF speed > MAX_SPEED THEN
        speed := MAX_SPEED
    ELSE IF speed < 0 THEN
        speed := 0
    END IF
    g_speed[id] := speed
    CALL hw_write_pwm(id, speed * 2)
    RETURN 0
END FUNCTION
~~~

- **LLR-MOTOR-MOTOR_SET_SPEED-001** (Interface, Lines 6): The `motor_set_speed` function shall accept the parameters `id` (`uint8_t`, input) and `speed` (`int32_t`, input) and shall return a value of type `int`.
- **LLR-MOTOR-MOTOR_SET_SPEED-002** (Functional, Lines 9): When `id >= 4U`, the `motor_set_speed` function shall return `-1`.
- **LLR-MOTOR-MOTOR_SET_SPEED-003** (Functional, Lines 12): When `id < 4U` and `speed > MAX_SPEED`, the `motor_set_speed` function shall set `speed` to `MAX_SPEED`.
- **LLR-MOTOR-MOTOR_SET_SPEED-004** (Functional, Lines 14): When `id < 4U`, `speed <= MAX_SPEED`, and `speed < 0`, the `motor_set_speed` function shall set `speed` to `0`.
- **LLR-MOTOR-MOTOR_SET_SPEED-005** (Functional, Lines 16-18): When `id < 4U`, the `motor_set_speed` function shall set `g_speed[id]` to `speed`, call `hw_write_pwm(id, speed * 2)`, and return `0`.

### `motor_step`

*Source: `src/motor.c:22-41`*

**Description:** Runs one step of the motor state machine.

**Pseudocode:**

~~~
FUNCTION motor_step(event: uint8_t)
    SELECT g_state
        CASE MOTOR_OFF:
            IF event == 1U THEN
                g_state := MOTOR_ON
                CALL log_event("on")
            END IF
            BREAK
        CASE MOTOR_ON:
        CASE MOTOR_FAULT:
            IF hw_fault() AND (event != 2U) THEN
                g_state := MOTOR_FAULT
            END IF
            BREAK
        OTHERWISE:
            g_state := MOTOR_OFF
            BREAK
    END SELECT
END FUNCTION
~~~

- **LLR-MOTOR-MOTOR_STEP-001** (Interface, Lines 22): The `motor_step` function shall accept the parameter `event` (`uint8_t`) and shall not return a value.
- **LLR-MOTOR-MOTOR_STEP-002** (Functional, Lines 27-28): When `g_state == MOTOR_OFF` and `event == 1U`, the `motor_step` function shall set `g_state` to `MOTOR_ON` and call `log_event("on")`.
- **LLR-MOTOR-MOTOR_STEP-003** (Functional, Lines 34): When `g_state == MOTOR_ON OR g_state == MOTOR_FAULT`, `hw_fault()`, and `event != 2U`, the `motor_step` function shall set `g_state` to `MOTOR_FAULT`.
- **LLR-MOTOR-MOTOR_STEP-004** (Functional, Lines 38): When `g_state != MOTOR_OFF AND g_state != MOTOR_ON AND g_state != MOTOR_FAULT`, the `motor_step` function shall set `g_state` to `MOTOR_OFF`.

### `motor_total`

*Source: `src/motor.c:44-65`*

**Description:** Computes the sum of speeds over all motors

**Pseudocode:**

~~~
FUNCTION motor_total(buf: const int32_t *, n: uint32_t) RETURNS int32_t
    DECLARE sum := 0
    DECLARE k : uint32_t
    IF buf == NULL OR n == 0U THEN
        RETURN 0
    END IF
    FOR k FROM 0U TO n - 1
        IF buf[k] < 0 THEN
            CONTINUE
        END IF
        sum := sum + buf[k]
        IF sum > 100000 THEN
            BREAK
        END IF
    END FOR
    WHILE NOT hw_ready() DO
        CALL wait_ms(1)
    END WHILE
    DO
        i := poll()
    LOOP WHILE i != 0
    RETURN sum
END FUNCTION
~~~

- **LLR-MOTOR-MOTOR_TOTAL-001** (Interface, Lines 44): The `motor_total` function shall accept the parameters `buf` (`const int32_t *`) and `n` (`uint32_t`) and shall return a value of type `int32_t`.
- **LLR-MOTOR-MOTOR_TOTAL-002** (Functional, Lines 46): The `motor_total` function shall set `sum` to `0`.
- **LLR-MOTOR-MOTOR_TOTAL-003** (Functional, Lines 48): When `buf == NULL OR n == 0U`, the `motor_total` function shall return `0`.
- **LLR-MOTOR-MOTOR_TOTAL-004** (Functional, Lines 51): When `buf != NULL` and `n != 0U`, for each value of `k` from `0U` to `n - 1`, when `buf[k] < 0`, the `motor_total` function shall continue with the next iteration of the loop.
- **LLR-MOTOR-MOTOR_TOTAL-005** (Functional, Lines 53): When `buf != NULL` and `n != 0U`, for each value of `k` from `0U` to `n - 1`, when `buf[k] >= 0`, the `motor_total` function shall add `buf[k]` to `sum`.
- **LLR-MOTOR-MOTOR_TOTAL-006** (Functional, Lines 55): When `buf != NULL` and `n != 0U`, for each value of `k` from `0U` to `n - 1`, when `buf[k] >= 0` and `sum > 100000`, the `motor_total` function shall exit the loop.
- **LLR-MOTOR-MOTOR_TOTAL-007** (Functional, Lines 59): When `buf != NULL` and `n != 0U`, while `NOT hw_ready()` holds, the `motor_total` function shall call `wait_ms(1)`.
- **LLR-MOTOR-MOTOR_TOTAL-008** (Functional, Lines 62): When `buf != NULL` and `n != 0U`, in each iteration of the loop that runs at least once and repeats while `i != 0` holds, the `motor_total` function shall set `i` to `poll()`.
- **LLR-MOTOR-MOTOR_TOTAL-009** (Functional, Lines 64): When `buf != NULL` and `n != 0U`, the `motor_total` function shall return `sum`.
