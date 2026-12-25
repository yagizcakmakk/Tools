#include <stdlib.h>
#include <errno.h>
long f(const char *s)
{
    long v;
    errno = 0;
    v = strtol(s, NULL, 0); /* HATA */
    return v;
}
