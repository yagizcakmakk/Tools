#include <string.h>
extern char b1[8];
int f(const char *s)
{
    int r = memcmp(s, "abc", 3U); /* HATA */
    r += memcmp(b1, s, 4U); /* HATA */
    return r;
}
