void fn(int a[4]);
void f(void)
{
    int small[3] = { 1, 2, 3 };
    fn(small); /* HATA */
}
