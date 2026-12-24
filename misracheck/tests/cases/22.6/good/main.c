#include <stdio.h>
void f(FILE *a)
{
    (void)fputc(1, a);
    (void)fclose(a);
    a = fopen("x", "w");
    (void)fputc(1, a);
    (void)fclose(a);
}
