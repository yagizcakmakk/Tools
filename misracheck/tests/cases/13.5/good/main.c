#include <string.h>
static int is_set(int x) { return x & 1; }
int f(int a, int b, const char *s)
{
    int r = 0;
    if ((b++ > 0) && (a > 0)) { r = 1; }
    if ((a > 0) && (is_set(b) == 1)) { r = 2; }
    if ((s != 0) && (strcmp(s, "x") == 0)) { r = 3; }
    return r;
}
