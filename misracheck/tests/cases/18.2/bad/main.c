int a[4];
int b[4];
long f(void)
{
    int *p = &a[1];
    int *q = &b[2];
    return q - p; /* HATA */
}
