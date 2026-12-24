int g(int a, int b);
int f(int a)
{
    int b = 0, c = 1;
    int t[2] = { 1, 2 };
    return g(a, b) + c + t[0];
}
