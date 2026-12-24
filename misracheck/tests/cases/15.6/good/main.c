int f(int a)
{
    if (a > 0) { a = 1; }
    else if (a < 0) { a = 2; }
    else { a = 3; }
    while (a > 5) { a--; }
    return a;
}
