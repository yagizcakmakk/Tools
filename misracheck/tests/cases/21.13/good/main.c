#include <ctype.h>
#include <stdio.h>
int f(char c, unsigned char u)
{
    int k = getchar();
    int r = isdigit((unsigned char)c);
    r += toupper(u);
    r += isalpha('a');
    r += isalpha(EOF);
    r += isspace(k);
    if ((c >= '0') && (c <= '9')) { r += isdigit(c); }
    return r;
}
