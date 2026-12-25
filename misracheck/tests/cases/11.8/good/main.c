#include <stdint.h>
void f(uint32_t *p, uint32_t *const k)
{
    const uint32_t *a = (const uint32_t *)p;
    uint32_t *b = (uint32_t *)k;
    uint32_t c = (uint32_t)*a;
    (void)b; (void)c;
}
