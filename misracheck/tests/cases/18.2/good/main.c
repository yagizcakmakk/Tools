int a[4];
long f(const int *x, const int *y)
{
    int *p = &a[1];
    int *q = &a[3];
    return (q - p) + (x - y);
}
