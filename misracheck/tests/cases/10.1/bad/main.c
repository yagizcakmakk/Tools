#include <stdint.h>
#include <stdbool.h>
enum e { E1, E2 };
void f(int8_t s, uint8_t u, bool b, char c, enum e en, float fl, int *p)
{
    int r = 0;
    if (s && b) { r = 1; } /* HATA */
    r = b + 1; /* HATA */
    u = u << b; /* HATA */
    r = s << 2; /* HATA */
    r = ~s; /* HATA */
    r = -u; /* HATA */
    r = en * 2; /* HATA */
    r = c * 2; /* HATA */
    r = -b; /* HATA */
    if (!p) { r = 2; } /* HATA */
    r = s & 1; /* HATA */
    r = fl ? 1 : 2; /* HATA */
    r = 1U << s; /* HATA */
    b++; /* HATA */
    (void)r;
}
