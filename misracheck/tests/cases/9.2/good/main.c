int a[2][2] = { { 1, 2 }, { 3, 4 } };
int z[2][2] = { 0 };
char s[2][4] = { "abc", "def" };
struct in { int x; int y; };
struct out { struct in i; int z; };
struct out o = { { 1, 2 }, 3 };
void f(void)
{
    struct in v = { 1, 2 };
    struct out w = { v, 3 };
    (void)w;
}
