int f(int a)
{
again:
    a--;
    if (a > 0) { goto again; } /* HATA */
    return a;
}
