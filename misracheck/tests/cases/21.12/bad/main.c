#include <fenv.h>
void f(void)
{
    (void)feclearexcept(FE_DIVBYZERO); /* HATA */
}
