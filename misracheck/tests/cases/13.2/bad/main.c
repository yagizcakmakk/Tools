extern volatile int v1;
int glob;
int inc(void) { glob++; return glob; }
int two(int a, int b);
int f(int i, int *a)
{
    int r = i++ + i; /* HATA */
    i = i++; /* HATA */
    a[i] = i++; /* HATA */
    r = two(i++, i); /* HATA */
    r = v1 + v1; /* HATA */
    r = inc() + glob * inc(); /* HATA */
    return r;
}
