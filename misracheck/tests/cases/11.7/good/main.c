#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
void f(const int *p)
{
    bool b = p != NULL;
    uintptr_t u = (uintptr_t)p;
    (void)b; (void)u;
}
