#include <stdint.h>
#define PORT (*(volatile uint32_t *)0x40000000U)
uint32_t f(uint8_t *p)
{
    uintptr_t a = (uintptr_t)p; /* HATA */
    PORT = 1U; /* HATA */
    return (uint32_t)a;
}
