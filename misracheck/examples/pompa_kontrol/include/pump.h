/* Pompa durum makinesi */
#ifndef PUMP_H
#define PUMP_H

#include <stdint.h>
#include "pk_types.h"

typedef enum
{
    PUMP_STOPPED,
    PUMP_STARTING,
    PUMP_RUNNING,
    PUMP_FAULT
} pump_state_t;

/* Bir denetim adımı; state güncellenir */
pk_status_t pump_step(pump_state_t *state, uint32_t mbar);

/* Basınca göre devir oranı, yüzde */
uint8_t pump_duty(uint32_t mbar);

#endif
