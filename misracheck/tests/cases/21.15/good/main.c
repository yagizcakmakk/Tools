#include <string.h>
#include <stdint.h>
void f(uint32_t *a, const uint32_t *b, void *v)
{
    (void)memcpy(a, b, 4U);
    (void)memcpy(v, b, 4U);
    (void)memset(a, 0, 4U);
}
