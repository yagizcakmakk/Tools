#include <string.h>
char buf[4];
size_t f(const char *s)
{
    const char ok[4] = { 'a', 'b', 'c', '\0' };
    (void)strcpy(buf, "abc");
    return strlen(ok) + strlen(s) + strlen("x");
}
