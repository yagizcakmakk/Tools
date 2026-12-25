struct s;
struct t;
void f(struct s *p, int *q)
{
    struct t *a = (struct t *)p; /* HATA */
    struct s *b = (struct s *)q; /* HATA */
    (void)a; (void)b;
}
