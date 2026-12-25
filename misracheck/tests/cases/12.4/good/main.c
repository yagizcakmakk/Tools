#include <stdint.h>
uint32_t a = 2U - 1U;
uint32_t b = 0xFFFFFFFFU;
uint32_t f(uint32_t x)
{
    return x - 1U;
}
int c = 1 - 2;
uint32_t d = (1U > 0U) ? 3U : (1U - 2U);
