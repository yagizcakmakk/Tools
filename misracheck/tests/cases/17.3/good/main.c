int power(int a, int b);
int f(int a, int (*cb)(int x))
{
    return power(a, 2) + cb(1);
}
