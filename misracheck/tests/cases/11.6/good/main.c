#include <stddef.h>
void f(void *v, int *p)
{
    void *a = NULL;
    void *b = (void *)0;
    void *c = p;
    (void)v; (void)a; (void)b; (void)c;
}
