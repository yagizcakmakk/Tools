extern int x;
const int y = 1;
unsigned z;
int f(void)
{
    static long k = 1;
    return (int)k;
}
