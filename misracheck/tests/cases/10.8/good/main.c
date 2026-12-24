#include <stdint.h>
void f(uint16_t a, uint16_t b, uint32_t w)
{
    uint32_t r = (uint32_t)a + b;
    uint8_t s = (uint8_t)(a >> 8);
    uint16_t t = (uint16_t)(a + b);
    uint32_t k = (uint32_t)(1U + 2U);
    int32_t n = (int32_t)w;
    (void)r; (void)s; (void)t; (void)k; (void)n;
}
