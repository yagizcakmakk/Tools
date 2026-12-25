int f(int a[4])
{
    return (int)(sizeof(a) / sizeof(a[0])); /* HATA */
}
