int f(int a)
{
    switch (a)
    {
        default:
        case 0: a = 3; break;
        case 1: a = 2; break;
    }
    switch (a)
    {
        case 1: a = 2; break;
        case 3:
        default: a = 3; break;
    }
    return a;
}
