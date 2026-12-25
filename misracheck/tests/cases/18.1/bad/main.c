int table[10];
int f(int i)
{
    int r = table[10]; /* HATA */
    int k;
    int *p = &table[11]; /* HATA */
    r += table[-1]; /* HATA */
    for (k = 0; k <= 10; k++) { r += table[k]; } /* HATA */
    p = table + 11; /* HATA */
    if ((i >= 0) && (i < 20)) { r += table[i]; } /* HATA */
    return r + *p; /* HATA */
}
int g(int m[2][3])
{
    int b[2][3] = { { 0, 0, 0 }, { 0, 0, 0 } };
    return b[1][3] + m[0][0]; /* HATA */
}
