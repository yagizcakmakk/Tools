int f(int a) /* HATA */
{
    if (a > 0) { return 1; }
}
int g(int a)
{
    if (a > 0) { return; } /* HATA */
    return 2;
}
