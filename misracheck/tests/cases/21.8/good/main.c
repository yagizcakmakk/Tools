#include <stdlib.h>
char *f(void) { return getenv("PATH"); }
void exit_loop(void);
void g(void) { exit_loop(); }
