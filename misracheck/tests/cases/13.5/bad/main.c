extern volatile int v;
int calls;
static int touch(void) { calls++; return calls; }
int f(int a, int b)
{
    int r = 0;
    if ((a > 0) && (b++ > 0)) { r = 1; } /* HATA */
    if ((a > 0) || (touch() > 0)) { r = 2; } /* HATA */
    if ((a > 0) && (v == 1)) { r = 3; } /* HATA */
    return r;
}
