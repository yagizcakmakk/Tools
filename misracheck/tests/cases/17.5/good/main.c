void fn(int a[4]);
void any(int a[]);
void f(int *p)
{
    int same[4] = { 1, 2, 3, 4 };
    int big[8] = { 0 };
    int small[2] = { 0 };
    fn(same);
    fn(big);
    fn(&big[4]);
    fn(p);
    any(small);
}
