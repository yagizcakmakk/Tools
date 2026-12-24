static int shared;
static int table[2] = { 1, 2 };
static const int *const ref = table;
int f(void)
{
    static int calls = 0;
    calls++;
    return calls + shared + *ref;
}
int g(void) { return shared + ref[1]; }
