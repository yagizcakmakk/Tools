int f(int a)
{
    while (a > 0)
    {
        a--;
        if (a == 3) { break; }
        if (a == 4) { break; } /* HATA */
    }
    return a;
}
