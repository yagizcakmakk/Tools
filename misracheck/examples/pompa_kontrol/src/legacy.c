/* Bilinçli ihlaller içeren modül. BEKLENEN notları command.c ile aynı anlamdadır. */
#include <stdio.h>
#include "legacy.h"

#define UNUSED_LIMIT 100 /* BEKLENEN: 2.5 */

uint32_t legacy_errors = 0U;

uint16_t legacy_checksum(const uint8_t *data, uint16_t length)
{
    uint16_t sum = 0U;
    uint16_t i = 0U;

    while (i < length)
    {
        sum += data[i];
        i++;
    }
    if (sum = 0U)                       /* BEKLENEN: 13.4, 14.3, 14.4 */
    {
        legacy_errors++;                /* BEKLENEN: 2.1 */
    }
    return sum;
}

int32_t legacy_scale(int32_t value, uint8_t shift)
{
    shift == 3U;                        /* BEKLENEN: 2.2 */
    return value << shift;              /* BEKLENEN: 10.1 */
}

uint8_t legacy_mode(uint8_t flags)
{
    uint8_t mode = 010U;                /* BEKLENEN: 7.1 */

    if ((flags & 1U) != 0U)
    {
        goto done;                      /* BEKLENEN: 15.1 */
    }
    mode = 2U;
done:
    return mode;
}

int32_t legacy_limit(int32_t value)
{
    int32_t result;

    if (value > 0)
    {
        result = value;
    }
    else if (value < -100)              /* BEKLENEN: 15.7 */
    {
        printf("limit\n");              /* BEKLENEN: 17.7, 21.6 */
    }
    return result;                      /* BEKLENEN: 9.1 */
}
