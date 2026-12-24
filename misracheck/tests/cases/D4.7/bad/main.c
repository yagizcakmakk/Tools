#include <stdio.h>
#include <string.h>
int f(const char *name)
{
    FILE *p = fopen(name, "r"); /* HATA */
    char b[4];
    fgets(b, 4, p); /* HATA */
    fclose(p); /* HATA */
    return (int)b[0];
}
