#include <stdint.h>
#include <stdbool.h>
enum a { A1, A2 };
struct s { unsigned int f : 4; };
uint16_t g(uint8_t v, struct s *p)
{
    uint8_t u8 = 255;
    uint8_t arr[3] = { 0 };
    int8_t s8 = -128;
    enum a e = A2;
    bool b = true;
    bool k = v > 3U;
    char c = 'A';
    float f = 1.0F;
    double d = f;
    int32_t i = s8;
    uint16_t w = v;
    p->f = 15U;
    u8 = v & 0x0FU;
    u8 += 1U;
    u8 = (uint8_t)w;
    switch (e)
    {
        case A1: break;
        default: break;
    }
    switch (v)
    {
        case 1: break;
        default: break;
    }
    (void)arr; (void)b; (void)k; (void)c; (void)d; (void)i;
    return v;
}
void h(struct s *p)
{
    (void)g(200U, p);
}
