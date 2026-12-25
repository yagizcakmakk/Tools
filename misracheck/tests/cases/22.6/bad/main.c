#include <stdio.h>
void f(FILE *a)
{
    (void)fclose(a);
    (void)fputc(1, a); /* HATA */
}
