int f(int a)
{
    int r = 0;
    if (a > 0) { r = 1; }
    return r;
}
void g(void) { }
int labelled(int a)
{
    int r = 0;
    if (a > 0) { goto done; }
    r = 1;
done:
    return r;
}
