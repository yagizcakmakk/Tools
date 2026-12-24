#include "h.h"
int count;
void f(void) { }
static int s;
static void g(void) { s = 1; }
int main(void) { g(); return 0; }
