#include <stdlib.h>
void *f(void)
{
    return malloc(10U); /* HATA */
}
void g(void *p)
{
    free(p); /* HATA */
}
