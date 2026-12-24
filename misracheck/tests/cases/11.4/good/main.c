#include <stdint.h>
#include <stddef.h>
void f(uint8_t *p, void *v)
{
    uint8_t *a = NULL;
    uint8_t *b = (uint8_t *)0;
    uintptr_t c = (uintptr_t)v;
    (void)p; (void)a; (void)b; (void)c;
}
