#include <string.h>
struct s { char a; int b; };
int f(const struct s *a, const struct s *b, const float *x, const float *y)
{
    int r = memcmp(a, b, sizeof(struct s)); /* HATA */
    r += memcmp(x, y, sizeof(float)); /* HATA */
    return r;
}
