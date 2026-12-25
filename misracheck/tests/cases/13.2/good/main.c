extern volatile int v1;
int two(int a, int b);
static int pure(int x) { return x + 1; }
int f(int i, int *a)
{
    int r = i++;
    i = i + 1;
    r = (i++ > 0) ? i : 0;
    r += v1;
    v1 = v1 & 1;
    a[0] = i++;
    if ((i++ > 0) && (i < 5)) { r = 1; }
    r = pure(i) + pure(r) + two(i, i);
    return r;
}
