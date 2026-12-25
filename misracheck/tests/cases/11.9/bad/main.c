int f(int *p)
{
    int *q = 0; /* HATA */
    int r = 0;
    if (p == 0) { r = 1; } /* HATA */
    p = (r > 0) ? p : 0; /* HATA */
    (void)p;
    (void)q;
    return r;
}
