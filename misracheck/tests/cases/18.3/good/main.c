int a[4];
int b[4];
int f(void)
{
    int *p = a;
    int *q = &a[3];
    return ((p < q) && (p != b)) ? 1 : 0;
}
