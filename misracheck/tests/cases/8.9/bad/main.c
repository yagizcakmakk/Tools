static int calls; /* HATA */
int f(void)
{
    calls++;
    return calls;
}
