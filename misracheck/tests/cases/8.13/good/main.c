#include <string.h>
struct pt { int x; int a[2]; };
void set(int *p) { *p = 1; }
int get(const int *p) { return *p; }
void inc(struct pt *q) { q->a[1]++; }
int *pass(int *p) { return p; }
void fwd(int *p) { set(p); }
void clear(char *b) { (void)memset(b, 0, 4U); }
int call(int (*f)(void)) { return f(); }
void out(int **pp, int *p) { *pp = p; }
int *addr(struct pt *q) { return &q->x; }
