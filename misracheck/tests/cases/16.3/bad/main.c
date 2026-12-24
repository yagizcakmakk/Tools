int f(int a)
{
    switch (a)
    {
        case 1: /* HATA */
            a = 2;
        case 2:
            break;
        case 3: /* HATA */
            if (a > 0) { break; }
        case 4: /* HATA */
            return 1;
        default: /* HATA */
            a = 4;
    }
    return a;
}
