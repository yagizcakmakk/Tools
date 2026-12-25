#include <stdio.h>
void f(void)
{
    FILE *r = fopen("tmp", "r");
    FILE *s = fopen("tmp", "r");
    FILE *w = fopen("other", "w");
    (void)fclose(r);
    (void)fclose(s);
    (void)fclose(w);
    w = fopen("tmp", "w");
    (void)fclose(w);
}
