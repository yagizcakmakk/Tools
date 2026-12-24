#include <stdatomic.h> /* HATA */
_Noreturn void stop(void); /* HATA */
_Alignas(8) int a; /* HATA */
int f(int x)
{
    return _Generic(x, int: 1, default: 0); /* HATA */
}
