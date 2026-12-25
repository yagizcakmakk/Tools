int f(int a)
{
    if (a > 0)
        a = 1; /* HATA */
    else
        a = 2; /* HATA */
    while (a > 5)
        a--; /* HATA */
    for (; a < 5; a++)
        ; /* HATA */
    do a--; while (a > 0); /* HATA */
    return a;
}
