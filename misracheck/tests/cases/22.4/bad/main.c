#include <stdio.h>
void f(void)
{
    FILE *r = fopen("tmp", "r");
    (void)fprintf(r, "x"); /* HATA */
    (void)fclose(r);
}
