#include <string.h>
char buf[4];
void f(const char *s)
{
    (void)memcpy(buf, s, 5U); /* HATA */
    (void)memset(buf, 0, sizeof(buf) + 1U); /* HATA */
    (void)memcmp(buf, s, 0U); /* HATA */
}
