#include <stdint.h>
inline static int32_t f(int32_t x)
{
    return x;
}
int32_t g(void) { return f(1); }
