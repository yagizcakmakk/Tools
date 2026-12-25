int a __attribute__((aligned(4))); /* HATA */
int f(int x)
{
    __asm__("nop"); /* HATA */
    return ({ int y = x; y + 1; }); /* HATA */
}
int g(int x)
{
    return x ?: 1; /* HATA */
}
int h = 0b101; /* HATA */
__inline int k(void); /* HATA */
typeof(h) i; /* HATA */
