int g(int a);
void f(int *p, int a, int b)
{
    a = b++; /* HATA */
    *p++ = 0; /* HATA */
    a = g(b) + b--; /* HATA */
    (void)a;
}
