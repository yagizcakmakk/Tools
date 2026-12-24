void f(int a)
{
    int b;
    a + 1; /* HATA */
    a == 2; /* HATA */
    b = a; /* HATA */
}
int g(int *p)
{
    int x = 0;
    x = *p; /* HATA */
    x = p[1];
    *p++; /* HATA */
    p = p; /* HATA */
    return x + *p;
}
