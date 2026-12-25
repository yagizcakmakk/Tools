int fact(int n) /* HATA */
{
    return (n <= 1) ? 1 : (n * fact(n - 1));
}
int odd(int n);
int even(int n) /* HATA */
{
    return (n == 0) ? 1 : odd(n - 1);
}
int odd(int n) /* HATA */
{
    return (n == 0) ? 0 : even(n - 1);
}
