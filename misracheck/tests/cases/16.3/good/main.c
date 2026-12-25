int f(int a)
{
    switch (a)
    {
        case 1:
        case 2:
            a = 2;
            break;
        case 3: { a = 3; break; }
        default:
            a = 4;
            break;
    }
    return a;
}
