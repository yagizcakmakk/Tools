int f(int a)
{
    switch (a)
    {
        case 1: a = 2; break;
        case 2: a = 3; break;
    }
    return a;
}
int g(int a)
{
    switch (a)
    {
        case 1:
            a = 2;
            break;

        default: 
            break;
    }
    return a;
}
