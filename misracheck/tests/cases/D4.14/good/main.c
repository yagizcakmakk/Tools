#include <stdio.h>
int table[10];
int f(void)
{
    int r = -1;
    int i = 0;
    (void)scanf("%d", &i);
    if ((i >= 0) && (i < 10))
    {
        r = table[i];
    }
    return r;
}
int g(int i)
{
    return table[i];
}
