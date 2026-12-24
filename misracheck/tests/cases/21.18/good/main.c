#include <string.h>
char buf[4];
void f(const char *s, size_t n)
{
    (void)memcpy(buf, s, 4U);
    (void)memset(buf, 0, sizeof(buf));
    (void)strncpy(buf, s, sizeof(buf) - 1U);
    if (n < sizeof(buf)) { (void)memcpy(buf, s, n); }
}
