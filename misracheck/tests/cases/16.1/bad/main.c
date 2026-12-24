int f(int a)
{
    switch (a)
    {
        int b; /* HATA */
        case 1:
            b = 1;
            a = b;
            break;
        default:
            break;
    }
    switch (a) /* HATA */
    case 1: a = 2;
    return a;
}
