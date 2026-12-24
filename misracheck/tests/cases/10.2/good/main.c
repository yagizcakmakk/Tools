#include <stdint.h>
void f(char c, int8_t s, uint8_t u)
{
    char d = c + 1;
    d = '0' + u;
    d = c - s;
    int r = c - '0';
    (void)d;
    (void)r;
}
