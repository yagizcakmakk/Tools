#include <stdint.h>
#include <stdbool.h>
enum a { A1, A2 };
void f(int32_t s, bool b, char c, float fl)
{
    enum a e = (enum a)s; /* HATA */
    bool t = (bool)s; /* HATA */
    int32_t i = (int32_t)b; /* HATA */
    char d = (char)fl; /* HATA */
    float g = (float)c; /* HATA */
    (void)e; (void)t; (void)i; (void)d; (void)g;
}
