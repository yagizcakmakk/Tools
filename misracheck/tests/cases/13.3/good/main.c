void f(int a, const int *p)
{
    a++;
    --a;
    for (int i = 0; i < 3; i++) { a = p[i]; }
    (a > 0) ? a++ : 0;
}
