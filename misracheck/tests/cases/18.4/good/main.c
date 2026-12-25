int f(int *p, int n)
{
    p++;
    --p;
    p = &p[n];
    return p[n + 1];
}
