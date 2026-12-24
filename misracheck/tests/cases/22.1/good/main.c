#include <stdlib.h>
#include <stdio.h>
void keep(int *p);
int *make(void)
{
    int *p = malloc(4U);
    return p;
}
int f(void)
{
    int r = 0;
    int *p = malloc(4U);
    int *q = malloc(4U);
    FILE *s = fopen("a", "r");
    if (p == NULL) { r = 1; } else { free(p); }
    if (s != NULL) { (void)fclose(s); }
    keep(q);
    return r;
}
