int f(int a, int b)
{
    int c = a;
    a = b;
    if (a == b) { c = 2; }
    for (b = 0; b < 3; b += 1) { c += b; }
    return a + c;
}
