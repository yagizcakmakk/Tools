#include <stdlib.h>
int st[4];
void f(void)
{
    int a = 1;
    int *p = &a;
    int *q = malloc(4U);
    free(p); /* HATA */
    free(st); /* HATA */
    free(q);
    free(q); /* HATA */
}
