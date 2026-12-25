#include <stdarg.h>
int f(int n, ...)
{
    int r;
    va_list ap; /* HATA */
    va_start(ap, n); /* HATA */
    r = va_arg(ap, int); /* HATA */
    va_end(ap); /* HATA */
    return r;
}
