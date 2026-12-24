#include <stddef.h>
typedef void (*fp_t)(short n);
void g(short n);
void f(fp_t p)
{
    fp_t a = NULL;
    fp_t b = g;
    fp_t c = &g;
    (void)p;
    (void)a; (void)b; (void)c;
}
