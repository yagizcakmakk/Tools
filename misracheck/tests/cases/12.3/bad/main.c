int f(int a)
{
    int b = 0;
    b = 1, a = 2; /* HATA */
    for (; a < 10; a++, b++) { } /* HATA */
    return a + b;
}
