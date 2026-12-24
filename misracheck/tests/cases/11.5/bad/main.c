#include <stdint.h>
void f(void *v)
{
    uint32_t *a = (uint32_t *)v; /* HATA */
    uint8_t *b = v; /* HATA */
    (void)a; (void)b;
}
