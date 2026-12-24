static int twice(int x) { return 2 * x; }
void f(int x, int y)
{
    int a[2] = { x + y, x - y };
    int b[1] = { twice(x) };
    int s = x++;
    (void)a; (void)b; (void)s;
}
