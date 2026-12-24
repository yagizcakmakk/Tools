#include <stdint.h>
#include <stdbool.h>
enum e { E1 };
void f(int *p, enum e k)
{
    bool b = (bool)p; /* HATA */
    int *q = (int *)k; /* HATA */
    char c = (char)p; /* HATA */
    (void)b; (void)q; (void)c;
}
