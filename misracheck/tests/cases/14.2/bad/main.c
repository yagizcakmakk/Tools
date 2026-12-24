int f(int n)
{
    int i;
    int j = 0;
    for (i = 0; i < n; i++) { i = i + 1; } /* HATA */
    for (i = 0; j < n; i++) { j++; } /* HATA */
    for (i = 0; i < n; ) { n--; i++; } /* HATA */
    for (j = 0; i < n; i++) { } /* HATA */
    for (i = 0; i < n; i++, j++) { } /* HATA */
    for (i = 0; i < n; i++) { n = n - 1; } /* HATA */
    return j;
}
