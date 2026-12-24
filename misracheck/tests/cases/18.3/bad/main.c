int a[4];
int b[4];
int f(void)
{
    int *p = a;
    int *q = b;
    return (p < q) ? 1 : 0; /* HATA */
}
