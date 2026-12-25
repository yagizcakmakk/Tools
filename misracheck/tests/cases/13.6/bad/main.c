int g(void);
int f(int i)
{
    int s = (int)sizeof(i++); /* HATA */
    s += (int)sizeof(g()); /* HATA */
    return s;
}
