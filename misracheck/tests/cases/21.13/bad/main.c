#include <ctype.h>
#include <stdint.h>
int f(char c, int8_t s)
{
    int r = isdigit(c); /* HATA */
    r += toupper(s); /* HATA */
    r += isalpha(256); /* HATA */
    return r;
}
