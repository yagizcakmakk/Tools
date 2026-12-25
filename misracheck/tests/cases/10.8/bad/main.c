#include <stdint.h>
void f(uint16_t a, uint16_t b, int32_t i, int32_t j)
{
    uint32_t r = (uint32_t)(a + b); /* HATA */
    uint32_t s = (uint32_t)(i + j); /* HATA */
    float g = (float)(i * j); /* HATA */
    (void)r; (void)s; (void)g;
}
