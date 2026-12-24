#include <stdio.h>
#include <string.h>
void f(FILE *a, FILE *b)
{
    FILE c = *a; /* HATA */
    (void)memcpy(a, b, 4U); /* HATA */
    (void)c;
}
