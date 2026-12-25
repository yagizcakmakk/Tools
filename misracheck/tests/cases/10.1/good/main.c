#include <stdint.h>
#include <stdbool.h>
enum e { E1, E2 };
void f(int8_t s, uint8_t u, bool b, char c, enum e en, float fl, const int *p, const int *t)
{
    int r = 0;
    if (b && (s > 0)) { r = 1; }
    if (!b) { r = 2; }
    u = u << 2;
    u = u & 0x0FU;
    u = ~u;
    r = -s;
    if (en == E1) { r = t[en]; }
    if (en < E2) { r = 4; }
    c = c + 1;
    if (c == 'a') { r = 3; }
    if (p != 0) { r = 5; }
    fl = -fl;
    r = b ? 1 : 2;
    r++;
    (void)r;
}
