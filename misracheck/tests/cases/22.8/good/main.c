#include <stdlib.h>
#include <errno.h>
long f(const char *s)
{
    long v;
    errno = 0;
    v = strtol(s, NULL, 0);
    if (errno != 0) { v = 0; }
    return v;
}
