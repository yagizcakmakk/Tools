#include <stdlib.h>
#include <errno.h>
long f(const char *s)
{
    long v = strtol(s, NULL, 0); /* HATA */
    if (errno != 0) { v = 0; }
    return v;
}
