#include <setjmp.h> /* HATA */
jmp_buf b; /* HATA */
void f(void) { longjmp(b, 1); } /* HATA */
