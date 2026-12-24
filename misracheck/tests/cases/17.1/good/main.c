int printf_like(const char *fmt, ...);
int f(void) { return printf_like("%d", 1); }
