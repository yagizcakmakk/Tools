#include <stdint.h>
uint32_t f(uint8_t a, uint32_t w, uint32_t n)
{
    uint32_t r = a << 8; /* HATA */
    r = w << 32; /* HATA */
    r = 1U << 10; /* HATA */
    if (n < 40U) { r = w << n; } /* HATA */
    return r;
}
