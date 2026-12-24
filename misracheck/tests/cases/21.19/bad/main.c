#include <stdlib.h>
#include <locale.h>
void f(void)
{
    char *a = getenv("A"); /* HATA */
    char *b;
    b = setlocale(LC_ALL, 0); /* HATA */
    localeconv()->decimal_point = a; /* HATA */
    (void)b;
}
