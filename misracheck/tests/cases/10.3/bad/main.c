#include <stdint.h>
#include <stdbool.h>
enum a { A1, A2 };
enum b { B1 };
uint8_t g(uint16_t w)
{
    uint8_t u8 = 300U; /* HATA */
    int8_t s8 = 200; /* HATA */
    enum a e = B1; /* HATA */
    bool b = 1; /* HATA */
    char c = 65; /* HATA */
    float f = 1; /* HATA */
    uint8_t n = -1; /* HATA */
    int32_t i = 5U; /* HATA */
    u8 = w; /* HATA */
    u8 += w; /* HATA */
    s8 = 'a'; /* HATA */
    switch (e)
    {
        case 1: break; /* HATA */
        default: break;
    }
    (void)s8; (void)b; (void)c; (void)f; (void)n; (void)i;
    return w; /* HATA */
}
void h(void)
{
    (void)g(100000U); /* HATA */
}
