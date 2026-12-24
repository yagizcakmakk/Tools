#include <stdio.h>
int f(void)
{
    int r = 0;
    int c = getchar();
    if (c == EOF) { r = 1; }
    if (getchar() != EOF) { r = 2; }
    return r;
}
