int f(int a)
{
    while (a > 0)
    {
        a--;
        switch (a)
        {
            case 1: a = 0; break;
            default: a--; break;
        }
        for (;;) { a--; if (a < 9) { break; } }
        if (a == 4) { break; }
    }
    return a;
}
