#include <string.h>
char buf[4];
size_t f(void)
{
    const char raw[3] = { 'a', 'b', 'c' };
    (void)strcpy(buf, "long text"); /* HATA */
    return strlen(raw); /* HATA */
}
