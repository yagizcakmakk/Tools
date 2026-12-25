/* Kurallara uygun modül: bu dosyada hiçbir bulgu beklenmez. */
#include <stdbool.h>
#include <stdint.h>
#include "command.h"
#include "legacy.h"
#include "pump.h"
#include "ring_buffer.h"
#include "sensor.h"

#define MAIN_STEPS 8U

/* Komut ve eski yardımcı modüllerin kullanımı */
static bool commands_ok(void)
{
    static const uint8_t frame[3] = {1U, 2U, 3U};
    char name[8] = "";
    int32_t speed = command_value("S120");
    int32_t kind;
    int32_t percent = command_percent(speed, 240);
    uint16_t sum = legacy_checksum(frame, 3U);
    int32_t scaled = legacy_scale(1, 2U);
    int32_t limited = legacy_limit(speed);
    uint8_t mode = legacy_mode(1U);

    command_copy(name, "S120");
    kind = command_kind(name);
    legacy_errors = 0U;
    return (kind == 1) && (percent == 50) && (sum == 0U) && (scaled == 4) && (limited == speed) && (mode == 8U);
}

/* Bir denetim adımı: ölç, karar ver, geçmişe yaz */
static bool control_step(ring_buffer_t *history, pump_state_t *state)
{
    uint32_t mbar = 0U;
    pk_status_t status = sensor_read_mbar(0U, &mbar);

    if (status == PK_OK)
    {
        status = pump_step(state, mbar);
    }
    if (status == PK_OK)
    {
        status = rb_push(history, (int16_t)mbar);
    }
    return (status == PK_OK) && (pump_duty(mbar) <= 100U);
}

int main(void)
{
    static ring_buffer_t history;
    pump_state_t state = PUMP_STOPPED;
    int16_t average = 0;
    uint32_t step;
    bool ok = commands_ok();
    pk_status_t status = rb_init(&history);

    if (status != PK_OK)
    {
        ok = false;
    }
    for (step = 0U; step < MAIN_STEPS; step++)
    {
        if (!control_step(&history, &state))
        {
            ok = false;
        }
    }
    status = rb_average(&history, &average);
    return (ok && (status == PK_OK) && (average > 0)) ? 0 : 1;
}
