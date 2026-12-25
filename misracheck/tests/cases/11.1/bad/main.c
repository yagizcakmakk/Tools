typedef void (*fp16_t)(short n);
typedef void (*fp32_t)(int n);
void f(fp32_t p)
{
    fp16_t a = (fp16_t)p; /* HATA */
    fp16_t b = (fp16_t)0x8000; /* HATA */
    void *v = (void *)p; /* HATA */
    unsigned long n = (unsigned long)p; /* HATA */
    (void)a; (void)b; (void)v; (void)n;
}
