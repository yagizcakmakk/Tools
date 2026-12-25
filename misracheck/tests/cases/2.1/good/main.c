#include <stdlib.h>
int f(int a)
{
    if (a > 0)
    {
        return 1;
    }
    return a;
}
int g(int a)
{
    while (1)
    {
        a++;
        if (a > 10) { break; }
    }
    return a;
}
int h(int a)
{
    if (a == 1) { goto end; }
    a = 5;
end:
    return a;
}
int k(int a)
{
    do { a--; } while (0);
    for (;;) { if (a < 0) { return a; } a -= 1; }
}
