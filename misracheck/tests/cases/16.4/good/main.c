int f(int a)
{
    switch (a)
    {
        case 1: a = 2; break;
        default: a = 3; break;
    }
    switch (a)
    {
        case 1: a = 2; break;
        default:
            /* nothing to do: other values are valid */
            break;
    }
    return a;
}
