int table[10];
int f(int i, unsigned char c, const int *q)
{
    int r = table[9];
    const int *end = &table[10];
    int k;
    for (k = 0; k < 10; k++) { r += table[k]; }
    if ((i >= 0) && (i < 10)) { r += table[i]; }
    r += table[c & 7];
    r += table[c % 10];
    r += q[100];
    while (k > 0) { k--; r += table[k]; }
    return r + ((q != end) ? 1 : 0);
}
