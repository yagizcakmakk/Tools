int f(int a)
{
    if (a > 5)
    {
        while (a > 0) { a--; if (a == 3) { goto out; } }
    }
out:
    return a;
}
