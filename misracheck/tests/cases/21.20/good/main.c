#include <stdlib.h>
#include <stdio.h>
void f(void)
{
    const char *a = getenv("A");
    (void)puts(a);
    a = getenv("B");
    (void)puts(a);
}
