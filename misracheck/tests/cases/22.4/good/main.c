#include <stdio.h>
void f(void)
{
    FILE *r = fopen("tmp", "r+");
    FILE *w = fopen("tmp2", "w");
    (void)fprintf(r, "x");
    (void)fprintf(w, "x");
    (void)fclose(r);
    (void)fclose(w);
}
