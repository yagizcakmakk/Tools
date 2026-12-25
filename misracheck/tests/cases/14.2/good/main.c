#include <stdbool.h>
int f(int n)
{
    bool done = false;
    int s = 0;
    int i;
    for (i = 0; (i < n) && (!done); i++) { if (s > 3) { done = true; } s += i; }
    for (int k = n; k > 0; k -= 2) { s += k; }
    for (;;) { s++; if (s > 100) { break; } }
    for (; i < n; ++i) { s--; }
    return s;
}
