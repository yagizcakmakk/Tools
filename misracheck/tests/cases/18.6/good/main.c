int store;
int *glob;
int *f(int *q)
{
    static int st = 1;
    int loc = 1;
    int *p = &loc;
    *p = 2;
    glob = &store;
    if (loc > 0) { return &st; }
    return q;
}
int val(void) { int a = 1; int *p = &a; return *p; }
