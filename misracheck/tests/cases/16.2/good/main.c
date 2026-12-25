int f(int a, int b)
{
    switch (a)
    {
        case 1:
            switch (b) { case 1: a = 2; break; default: a = 3; break; }
            break;
        default:
            break;
    }
    return a;
}
