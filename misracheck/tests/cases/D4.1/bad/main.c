#include <stdlib.h>
#include <stdint.h>
int32_t ratio(int32_t a, int32_t b)
{
    return a / b; /* HATA */
}
int32_t first(void)
{
    int32_t r;
    int32_t *p = (int32_t *)malloc(4U * sizeof(int32_t));
    p[0] = 1; /* HATA */
    r = p[0];
    free(p);
    return r;
}
