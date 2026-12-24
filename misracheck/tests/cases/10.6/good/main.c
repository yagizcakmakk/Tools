#include <stdint.h>
void f(uint16_t a, uint16_t b, uint32_t w)
{
    uint16_t s = a + b;
    uint32_t r = (uint32_t)a + b;
    uint32_t t = a;
    uint32_t c = 200U + 100U;
    r = w + a;
    (void)r; (void)s; (void)t; (void)c;
}
