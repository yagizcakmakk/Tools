#include <stdint.h>
void f(uint16_t a, uint16_t b, uint32_t w)
{
    uint32_t r = w * (a + b); /* HATA */
    r += (a + b); /* HATA */
    if ((a * b) == w) { r = 0U; } /* HATA */
    (void)r;
}
