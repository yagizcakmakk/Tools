extern void *memcpy(void *a, const void *b, unsigned long n); /* HATA */
int _file_scope; /* HATA */
void f(void)
{
    int __local = 0; /* HATA */
    (void)__local;
}
