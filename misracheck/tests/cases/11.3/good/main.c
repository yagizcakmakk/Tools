#include <stdint.h>
void f(uint32_t *p, void *v)
{
    uint8_t *a = (uint8_t *)p;
    const uint32_t *b = (const uint32_t *)p;
    char *c = (char *)p;
    uint32_t *d = (uint32_t *)v;
    (void)a; (void)b; (void)c; (void)d;
}
