struct s { int a; };
void f(int a, int *p, struct s v)
{
    a = 1; /* HATA */
    p++; /* HATA */
    v.a = 2; /* HATA */
    (void)a; (void)p; (void)v;
}
