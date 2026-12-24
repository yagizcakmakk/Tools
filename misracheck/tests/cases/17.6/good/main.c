static int f(int a[20])
{
    static int k = 1;
    return a[0] + k;
}
int g(int *p) { return f(p); }
