#include <stdbool.h>
int f(int a, bool b)
{
    switch (a == 0) /* HATA */
    {
        case false: a = 2; break;
        default: a = 3; break;
    }
    switch (b) /* HATA */
    {
        case false: a = 2; break;
        default: a = 3; break;
    }
    return a;
}
