struct node { struct node *next; int v; };
typedef int (*op_t)(int a, int b);
static int add(int a, int b) { return a + b; }
int f(struct node *n)
{
    op_t t[2] = { add, &add };
    int m[2][3] = { { 1, 2, 3 }, { 4, 5, 6 } };
    const struct node z = { .v = 3, .next = 0 };
    for (int i = 0; i < 2; ++i) { n->v += t[i](i, m[i][1]); }
    return n->v + z.v + (int)sizeof(struct node[2]);
}
