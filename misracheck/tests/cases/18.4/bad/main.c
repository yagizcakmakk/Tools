int f(int *p, int n)
{
    p = p + 1; /* HATA */
    p -= n; /* HATA */
    return *(p + n); /* HATA */
}
