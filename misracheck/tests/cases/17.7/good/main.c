int g(int a);
void h(int a);
int f(int a)
{
    int r = g(a);
    (void)g(a);
    h(a);
    if (g(r) > 0) { r = 1; }
    return r;
}
