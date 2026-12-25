#include <stddef.h>
struct s { int *p; int n; };
int f(int *p)
{
    int *q = NULL;
    int *a[2] = { 0 };
    struct s v = { 0 };
    int r = 0;
    if (p == NULL) { r = 1; }
    if (p == (void *)0) { r = 2; }
    if (r == 0) { r = 3; }
    (void)q; (void)a; (void)v;
    return r;
}
