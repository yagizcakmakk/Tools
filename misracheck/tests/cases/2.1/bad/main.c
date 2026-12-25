int f(int a)
{
    return a;
    a = 1; /* HATA */
}
int g(int a)
{
    while (1)
    {
        a++;
    }
    return a; /* HATA */
}
int h(unsigned char c)
{
    int r = 0;
    if (c > 300)
    {
        r = 1; /* HATA */
    }
    return r;
}
int s(int a)
{
    switch (a)
    {
        a = 2; /* HATA */
        case 1:
            break;
        default:
            break;
    }
    return a;
}
