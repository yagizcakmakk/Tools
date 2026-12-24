#include <stdint.h>
void f(const uint32_t *p, volatile uint32_t *q)
{
    uint32_t *a = (uint32_t *)p; /* HATA */
    uint32_t *b = (uint32_t *)q; /* HATA */
    uint8_t *c = (uint8_t *)p; /* HATA */
    (void)a; (void)b; (void)c;
}
