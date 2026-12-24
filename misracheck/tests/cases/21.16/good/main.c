#include <string.h>
#include <stdint.h>
enum e { E1 };
int f(const uint32_t *a, const uint32_t *b, const enum e *x, const enum e *y, int *const *p, int *const *q)
{
    return memcmp(a, b, 4U) + memcmp(x, y, 4U) + memcmp(p, q, 4U);
}
