int f(int a)
{
    switch (a)
    {
        case 1:
            if (a > 0)
            {
                case 2: /* HATA */
                    a = 1;
            }
            break;
        default:
            break;
    }
    return a;
}
