enum e { A, B };
int f(int a, enum e k)
{
    switch (a & 1) { case 0: a = 2; break; default: a = 3; break; }
    switch (k) { case A: a = 2; break; default: a = 3; break; }
    return a;
}
