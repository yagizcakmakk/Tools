#include <fenv.h>
int f(void) { return fegetround(); }
