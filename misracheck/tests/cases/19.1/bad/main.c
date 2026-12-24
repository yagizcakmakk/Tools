#include <string.h>
union u { int a; struct { short lo; short hi; } p; };
void f(union u *v)
{
    v->a = v->p.lo; /* HATA */
}
int t[10];
void g(void)
{
    (void)memcpy(&t[2], &t[0], 4U * sizeof(int)); /* HATA */
}
