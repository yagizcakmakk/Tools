#include <stdint.h>
#include <stdbool.h>
enum a { A1, A2 };
void f(int32_t s, char c, float fl, enum a k)
{
    bool t = (bool)0;
    bool u = (bool)1U;
    enum a e = (enum a)k;
    int32_t i = (int32_t)fl;
    uint8_t w = (uint8_t)s;
    int32_t j = (int32_t)k;
    char d = (char)s;
    uint8_t x = (uint8_t)c;
    (void)e; (void)t; (void)u; (void)i; (void)w; (void)j; (void)d; (void)x;
}
