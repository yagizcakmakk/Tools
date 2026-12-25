int f(void)
{
    int a = 1;
    const int c = 2;
    c = a; /* HATA */
    b = a; /* HATA */
    return a
} /* HATA */
int g(int x);
int h(void)
{
    return g(1, 2); /* HATA */
}
