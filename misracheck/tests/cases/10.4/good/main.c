#include <stdint.h>
#include <stdbool.h>
enum a { A1, A2 };
enum { LIMIT = 5 };
void f(int32_t s, uint32_t u, float fl, enum a e, bool b, char c, uint8_t w)
{
    int r = 0;
    if (s < LIMIT) { r = 1; }
    u = u + 1U;
    u = u + w;
    fl = fl * 2.0F;
    if (e == A2) { r = 2; }
    if (b == true) { r = 3; }
    c = c + 1;
    c += 1U;
    u = u << 2;
    r = b ? s : -1;
    (void)r;
}
