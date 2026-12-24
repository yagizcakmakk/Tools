#include <stdlib.h>
#include <errno.h>
double f(const char *s)
{
    double v;
    errno = 0;
    v = strtod(s, NULL);
    if (errno == 0) { v = 1.0; }
    return v;
}
