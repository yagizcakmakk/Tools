#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
double f(void)
{
    return sqrt(-1.0); /* HATA */
}
double g(double x)
{
    return fmod(x, 0.0); /* HATA */
}
size_t h(void)
{
    const char *p = NULL;
    return strlen(p); /* HATA */
}
double l(void)
{
    return log(0.0); /* HATA */
}
long k(const char *s)
{
    return strtol(s, NULL, 1); /* HATA */
}
