#include <stdio.h>
void f(void)
{
    (void)printf("x"); /* HATA */
    (void)putchar(1); /* HATA */
}
