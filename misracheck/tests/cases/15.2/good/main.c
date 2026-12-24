int f(int a)
{
    if (a > 0) { goto end; }
    a = 1;
end:
    return a;
}
