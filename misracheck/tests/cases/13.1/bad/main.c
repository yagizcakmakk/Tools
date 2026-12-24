extern volatile int v;
int next(void);
int cnt;
int next(void) { cnt++; return cnt; }
void f(int x)
{
    int a[2] = { v, 0 }; /* HATA */
    int b[2] = { x++, x }; /* HATA */
    int c[2] = { next(), 0 }; /* HATA */
    (void)a; (void)b; (void)c;
}
