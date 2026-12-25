int f(int a)
{
    if (a > 5) { goto inner; } /* HATA */
    if (a > 0)
    {
inner:
        a = 1;
    }
    return a;
}
