#include <stdlib.h>
#include <stdint.h>
int32_t ratio(int32_t a, int32_t b)
{
    int32_t r = 0;
    if (b != 0)
    {
        r = a / b;
    }
    return r;
}
uint32_t mod(uint32_t a, uint32_t n)
{
    return (n > 0U) ? (a % n) : 0U;
}
int32_t half(int32_t a)
{
    return a / 2;
}
int32_t first(void)
{
    int32_t r = 0;
    int32_t *p = (int32_t *)malloc(4U * sizeof(int32_t));
    if (p != NULL)
    {
        p[0] = 1;
        r = p[0];
        free(p);
    }
    return r;
}
