#include <stdint.h>
void f(uint16_t a, uint16_t b, uint8_t c, uint8_t d, int k)
{
    uint32_t r = a + b; /* HATA */
    uint16_t s = c << 8; /* HATA */
    r = (k > 0) ? (a * b) : a; /* HATA */
    (void)r; (void)s; (void)d;
}
uint32_t g(uint16_t a)
{
    return a * a; /* HATA */
}
