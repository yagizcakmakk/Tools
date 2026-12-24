#include <stdint.h>
void f(uint8_t *p, uint32_t *q)
{
    uint32_t *a = (uint32_t *)p; /* HATA */
    int16_t *b = (int16_t *)q; /* HATA */
    (void)a; (void)b;
}
