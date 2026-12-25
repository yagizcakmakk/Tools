/* Kurallara uygun modül: bu dosyada hiçbir bulgu beklenmez. */
#include <stddef.h>
#include "ring_buffer.h"

pk_status_t rb_init(ring_buffer_t *rb)
{
    pk_status_t status = PK_OK;

    if (rb == NULL)
    {
        status = PK_ERR_NULL;
    }
    else
    {
        rb->head = 0U;
        rb->count = 0U;
    }
    return status;
}

/* Tampon doluysa ya da içeriği bozuksa eklemez */
pk_status_t rb_push(ring_buffer_t *rb, int16_t value)
{
    pk_status_t status = PK_OK;

    if (rb == NULL)
    {
        status = PK_ERR_NULL;
    }
    else if (rb->head >= RB_CAPACITY)
    {
        status = PK_ERR_RANGE;
    }
    else if (rb->count >= RB_CAPACITY)
    {
        status = PK_ERR_FULL;
    }
    else
    {
        rb->data[rb->head] = value;
        rb->head++;
        if (rb->head == RB_CAPACITY)
        {
            rb->head = 0U;
        }
        rb->count++;
    }
    return status;
}

pk_status_t rb_average(const ring_buffer_t *rb, int16_t *average)
{
    pk_status_t status = PK_OK;

    if ((rb == NULL) || (average == NULL))
    {
        status = PK_ERR_NULL;
    }
    else if (rb->count == 0U)
    {
        status = PK_ERR_EMPTY;
    }
    else if (rb->count > RB_CAPACITY)
    {
        status = PK_ERR_RANGE;
    }
    else
    {
        int32_t sum = 0;
        uint8_t i;

        for (i = 0U; i < rb->count; i++)
        {
            sum += rb->data[i];
        }
        *average = (int16_t)(sum / (int32_t)rb->count);
    }
    return status;
}
