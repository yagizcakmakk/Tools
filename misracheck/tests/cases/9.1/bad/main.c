#include <stdint.h>
int f(int a)
{
    int x;
    int y;
    if (a > 0) { x = 1; }
    y = x; /* HATA */
    return y;
}
int g(void)
{
    int z;
    return z; /* HATA */
}
int h(void)
{
    int t[3];
    return t[1]; /* HATA */
}
int s(int a)
{
    struct { int v; } r;
    goto skip;
    r.v = a;
skip:
    return r.v; /* HATA */
}
