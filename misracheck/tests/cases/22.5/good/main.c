#include <stdio.h>
void f(FILE *a, FILE **out)
{
    FILE *b = a;
    *out = b;
}
