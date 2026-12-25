#include <stdlib.h>
static unsigned char pool[16];
void *f(void)
{
    return pool;
}
int g(int v)
{
    return abs(v);
}
