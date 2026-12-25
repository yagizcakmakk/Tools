int g(void);
int f(int a, int b)
{
    int c;
    a = b = 1; /* HATA */
    if ((c = g()) != 0) { a = c; } /* HATA */
    while (a = b) { b--; } /* HATA */
    return (a = 3); /* HATA */
}
