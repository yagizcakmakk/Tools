#include <stdarg.h>
#include <stddef.h>
#include <stdio.h>
#include <math.h>
struct s { int a; int b[2]; };
size_t o = offsetof(struct s, b);
static inline int k(void) { return 1; }
int f(const char *fmt, ...)
{
    va_list ap;
    int r;
    va_start(ap, fmt);
    r = va_arg(ap, int);
    va_end(ap);
    return r + k();
}
