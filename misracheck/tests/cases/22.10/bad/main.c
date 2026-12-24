#include <stdlib.h>
#include <errno.h>
int g(void);
double f(const char *s)
{
    double v;
    errno = 0;
    v = atof(s);
    if (errno == 0) { v = 1.0; } /* HATA */
    return v;
}
