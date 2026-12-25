#include <stdint.h>
extern volatile int flag;
int g(void);
int f(int8_t s, uint16_t u, int *p)
{
    int r = 0;
    int k = 0;
    if ((s < 10) || (s > 20)) { r = 1; }
    if (u > 65534U) { r = 2; }
    while (1) { r++; if (r > 5) { break; } }
    do { r--; } while (0);
    while (flag == 0) { }
    while (flag == 0) { }
    *p = 1;
    if (*p == 1) { k = g(); }
    if (k == 0) { r = 3; }
    for (k = 0; k < 4; k++) { if (k == 3) { r = 4; } }
    return r;
}
