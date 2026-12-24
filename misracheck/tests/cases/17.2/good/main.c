int c(void) { return 1; }
int b(void) { return c(); }
int a(void) { return b() + c(); }
