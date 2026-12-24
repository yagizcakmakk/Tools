int f(int a)
{
    switch (a) /* HATA */
    {
        case 1:
        default: a = 3; break;
    }
    return a;
}
