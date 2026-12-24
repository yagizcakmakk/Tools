#include <stdlib.h>
#include <stdio.h>
void f(void)
{
    const char *a = getenv("A");
    const char *b = getenv("B");
    (void)puts(a); /* HATA */
    (void)puts(b);
}
