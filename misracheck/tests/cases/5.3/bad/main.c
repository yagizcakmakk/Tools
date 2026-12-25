int count;
void f(int limit)
{
    int count = limit; /* HATA */
    {
        int limit = count; /* HATA */
        (void)limit;
    }
}
