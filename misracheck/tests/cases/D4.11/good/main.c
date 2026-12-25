#include <math.h>
#include <stdlib.h>
#include <string.h>
double f(void)
{
    return sqrt(0.0) + log(1.0) + acos(1.0);
}
size_t h(const char *p)
{
    size_t n = 0U;
    if (p != NULL)
    {
        n = strlen(p);
    }
    return n;
}
long k(const char *s)
{
    return strtol(s, NULL, 0) + strtol(s, NULL, 36);
}
