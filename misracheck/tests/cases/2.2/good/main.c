extern volatile int reg;
int h(void);
int f(int a)
{
    int b = 0;
    int n;
    (void)a;
    reg;
    (void)h();
    for (n = 0; n < a; n++)
    {
        b = b + n;
    }
    if (a > 0) { b = 1; }
    (a > 0) ? h() : 0;
    return b;
}
int loop(void)
{
    int last = 0;
    int cur;
    do
    {
        cur = h();
        if (cur == last) { cur = 0; }
        last = cur;
    } while (cur != 0);
    return 0;
}
