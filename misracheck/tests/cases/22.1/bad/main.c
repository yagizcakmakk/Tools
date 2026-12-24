#include <stdlib.h>
#include <stdio.h>
int f(int n)
{
    int r = 0;
    int *p = malloc(4U); /* HATA */
    FILE *s = fopen("a", "r"); /* HATA */
    if (n > 0)
    {
        free(p);
    }
    if (s != NULL) { r = 1; }
    return r;
}
void g(void)
{
    int *p = malloc(4U); /* HATA */
    p = malloc(8U);
    free(p);
}
