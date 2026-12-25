static void foo(void) { } /* HATA */
void bar(void)
{
    int count = 0; /* HATA */
    foo();
    (void)count;
}
