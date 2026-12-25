int f(int a)
{
    if (a > 0) { goto out; }
    a = 1;
out:
    return a;
}
