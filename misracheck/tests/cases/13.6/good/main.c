extern volatile int v;
int f(int i)
{
    int s = (int)sizeof(i + 1);
    s += (int)sizeof(v) + (int)sizeof(int[3]);
    return s;
}
