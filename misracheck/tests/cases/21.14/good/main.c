#include <string.h>
#include <stdint.h>
int f(const uint8_t *a, const uint8_t *b, const char *s)
{
    return memcmp(a, b, 4U) + strcmp(s, "abc");
}
