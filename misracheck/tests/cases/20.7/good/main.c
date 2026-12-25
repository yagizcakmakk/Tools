#define MUL(x, y) ((x) * (y))
#define CALL(f, x) f((x), 1)
#define PASS(x, y) two(x, y)
#define FIELD(s, m) ((s).m)
#define STR(x) #x
#define CAT(a, b) a##b
#define DECL(t, n) t n
#define ONLY(x, y) (x * y)
int two(int a, int b);
int a = MUL(1 + 2, 3);
int b = ONLY((1 + 2), (3 + 4));
DECL(int, c);
