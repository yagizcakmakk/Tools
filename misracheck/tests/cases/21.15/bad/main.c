#include <string.h>
#include <stdint.h>
void f(uint8_t *a, const uint32_t *b)
{
    (void)memcpy(a, b, 4U); /* HATA */
}
