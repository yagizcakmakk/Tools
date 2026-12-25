#include <string.h>
void init(int *p);
int f(int a)
{
    int x;
    int y;
    int t[3];
    static int st;
    if (a > 0) { x = 1; } else { x = 2; }
    init(&y);
    (void)memset(t, 0, sizeof(t));
    return x + y + t[0] + st;
}
int g(int n)
{
    int v;
    int i;
    int b[4];
    for (i = 0; i < 4; i++) { b[i] = n; }
    switch (n)
    {
        case 0: v = 1; break;
        default: v = 2; break;
    }
    return v + b[2] + (int)sizeof(v);
}
