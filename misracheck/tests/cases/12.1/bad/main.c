int f(int a, int b, int c)
{
    int r = a + b << c; /* HATA */
    if (a == b && c > 0) { r = 1; } /* HATA */
    r = a ? b : c - 1; /* HATA */
    r = (int)sizeof a + b; /* HATA */
    r = a * b + c; /* HATA */
    r = a - b / c; /* HATA */
    return r;
}
#if defined(A) && 1 + 1 > 1 /* HATA */
#endif
