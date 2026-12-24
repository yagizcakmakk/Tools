int f(int a)
{
    if (a > 0) { a = 1; }
    else if (a < 0) { a = 2; }
    if (a == 1) { a = 1; }
    else if (a == 2) { a = 2; }
    else { }
    return a;
}
