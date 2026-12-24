int g(int a, int b);
int f(int a, int b, int c, const int *p)
{
    int r = (a * b) + c;
    r = a * b / c;
    int s = (a + b) << c;
    if ((a == b) && (c > 0) && !r) { r = 1; }
    r = a + b - c;
    r = g(a + b, c);
    r = (a > b) ? a : (a - b);
    r = -a + p[0];
    r += a + b;
    return r + s + (int)sizeof(a);
}
