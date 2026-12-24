#define N 4
enum { M = 2 };
void f(int n, int p[])
{
    int a[N + M] = { 0 };
    int b[sizeof(int)] = { 0 };
    (void)n; (void)p; (void)a; (void)b;
}
