#define LIMIT 10
#define NAME(x) #x
#define FIELD(p, m) ((p).m)
#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
#define CLEAR(v) ((v) = 0)
#define NOTHING(x)
const char *n = NAME(abc);
