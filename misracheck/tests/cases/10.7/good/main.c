#include <stdint.h>
void f(uint16_t a, uint16_t b, uint32_t w)
{
    uint32_t r = w * a + b;
    uint16_t s = a + b + a;
    r = w * ((uint32_t)a + b);
    r = (w * a) * b;
    (void)r; (void)s;
}
