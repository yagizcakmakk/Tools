#include <stdint.h>
int f(int8_t s, uint16_t u)
{
    int r = 0;
    if ((s < 10) && (s > 20)) { r = 1; } /* HATA */
    if ((s < 10) || (s > 5)) { r = 2; } /* HATA */
    if (u > 70000U) { r = 3; } /* HATA */
    if (1 == 1) { r = 4; } /* HATA */
    while (s > 127) { r = 5; } /* HATA */
    r = (u >= 0U) ? r : 7; /* HATA */
    return r;
}
