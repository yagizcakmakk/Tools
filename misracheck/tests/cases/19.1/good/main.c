#include <string.h>
union u { int a; int b; };
struct s { int a; int b; };
int t[10];
void f(union u *v, struct s *w, union u *z)
{
    w->a = w->b;
    v->a = z->b;
    v->a = v->a;
    (void)memcpy(&t[5], &t[0], 4U * sizeof(int));
    (void)memmove(&t[1], &t[0], 4U * sizeof(int));
}
