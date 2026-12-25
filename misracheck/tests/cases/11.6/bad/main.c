#include <stdint.h>
void f(void *v)
{
    uint32_t a = (uint32_t)(uintptr_t)v; /* HATA */
    void *b = (void *)0x1234U; /* HATA */
    (void)a; (void)b;
}
