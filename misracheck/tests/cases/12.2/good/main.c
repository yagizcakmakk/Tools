#include <stdint.h>
uint32_t f(uint8_t a, uint32_t w, uint32_t n)
{
    uint32_t r = (uint32_t)a << 8;
    r = w << 31;
    r = a << 7;
    r = 1UL << 10;
    if (n < 32U) { r = w << n; }
    return r;
}
