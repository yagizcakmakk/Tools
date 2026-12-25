#include <stdint.h>
#include <stddef.h>
void g(const void *v);
void f(uint32_t *p)
{
    void *v = p;
    uint32_t *n = NULL;
    g(p);
    g(v);
    (void)n;
}
