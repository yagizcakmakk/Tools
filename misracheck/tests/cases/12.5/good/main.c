int f(const int *p)
{
    int a[4] = { 1, 2, 3, 4 };
    return (int)(sizeof(a) / sizeof(a[0])) + (int)sizeof(p) + a[0];
}
