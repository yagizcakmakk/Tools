#include <stddef.h>
struct s;
struct s *g(void);
void f(const struct s *p)
{
    struct s *a = NULL;
    const struct s *b = p;
    (void)g();
    (void)a; (void)b;
}
