#include <stdio.h>
int f(void)
{
    int r = 0;
    char c = (char)getchar();
    if (c == EOF) { r = 1; } /* HATA */
    if ((char)getchar() == EOF) { r = 2; } /* HATA */
    return r;
}
