typedef void (*cb_t)(int v);
void a(void);
void b(int n);
int c(int x) { return x; }
cb_t d;
void e(int n, int (*cb)(void));
