#include <limits.h>
int f(void)
{
    return 1 / 0; /* HATA */
}
int g(void)
{
    int a = INT_MAX;
    return a + 1; /* HATA */
}
int h(void)
{
    int *p = 0;
    return *p; /* HATA */
}
unsigned s(unsigned v)
{
    return v << 32U; /* HATA */
}
