#include <stdbool.h>
bool g(void);
void f(int a, const int *p, bool b)
{
    if (a != 0) { a = 1; }
    if (b) { a = 2; }
    if (g()) { a = 3; }
    if (!b && (p != 0)) { a = 4; }
    for (;;) { a++; if (a > 9) { break; } }
    while (true) { }
}
