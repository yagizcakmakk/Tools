int f(int a)
{
    switch (a)
    {
        case 1: a = 2; break;
        default: a = 3; break; /* HATA */
        case 2: a = 4; break;
    }
    return a;
}
