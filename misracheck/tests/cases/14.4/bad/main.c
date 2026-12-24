void f(int a, const int *p)
{
    if (a) { a = 1; } /* HATA */
    while (p) { p = 0; } /* HATA */
    do { a--; } while (a); /* HATA */
    for (; a; a--) { } /* HATA */
    while (1) { } /* HATA */
}
