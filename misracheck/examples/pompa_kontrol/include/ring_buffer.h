/* Sabit boyutlu halka tampon */
#ifndef RING_BUFFER_H
#define RING_BUFFER_H

#include <stdint.h>
#include "pk_types.h"

#define RB_CAPACITY 8U

typedef struct
{
    int16_t data[RB_CAPACITY];
    uint8_t head;       /* yazılacak yer */
    uint8_t count;      /* dolu eleman sayısı */
} ring_buffer_t;

pk_status_t rb_init(ring_buffer_t *rb);
pk_status_t rb_push(ring_buffer_t *rb, int16_t value);
pk_status_t rb_average(const ring_buffer_t *rb, int16_t *average);

#endif
