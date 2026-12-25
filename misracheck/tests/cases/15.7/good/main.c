int f(int a)
{
    if (a > 0) { a = 1; }
    else if (a < 0) { a = 2; }
    else { ; /* no action needed */ }
    if (a > 0) { a = 1; }
    if (a > 0) { a = 1; } else { a = 0; }
    return a;
}
