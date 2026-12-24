#include <limits.h>
int f(int b)
{
    return (b != 0) ? (1 / b) : 0;
}
unsigned g(void)
{
    unsigned a = UINT_MAX;
    return a + 1U;
}
unsigned s(unsigned v)
{
    return v << 31U;
}
int h(int *p)
{
    int r = 0;
    if (p != 0) { r = *p; }
    return r;
}
