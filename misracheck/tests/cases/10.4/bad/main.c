#include <stdint.h>
#include <stdbool.h>
enum a { A1, A2 };
enum b { B1 };
void f(int32_t s, uint32_t u, float fl, enum a e, bool b)
{
    int r = 0;
    if (s < u) { r = 1; } /* HATA */
    u = u + 1; /* HATA */
    fl = fl * 2; /* HATA */
    if (e == B1) { r = 2; } /* HATA */
    if (b == 0) { r = 3; } /* HATA */
    u += s; /* HATA */
    r = b ? s : u; /* HATA */
    (void)r;
}
