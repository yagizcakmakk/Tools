void f(char c, float fl)
{
    int r;
    r = c + 'a'; /* HATA */
    r = 1 - c; /* HATA */
    r = c + fl; /* HATA */
    (void)r;
}
