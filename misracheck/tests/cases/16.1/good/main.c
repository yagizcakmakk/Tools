int f(int a)
{
    switch (a)
    {
        case 1:
        case 2:
        {
            int b = a;
            a = b + 1;
            break;
        }
        default:
            a = 0;
            break;
    }
    return a;
}
