#include <stdlib.h>
#include <locale.h>
void f(void)
{
    const char *a = getenv("A");
    const struct lconv *l = localeconv();
    (void)a; (void)l;
}
