#include <stdio.h>
void f(void)
{
    FILE *r = fopen("tmp", "r");
    FILE *w = fopen("tmp", "w"); /* HATA */
    (void)fclose(r);
    (void)fclose(w);
}
