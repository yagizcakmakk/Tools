#include <signal.h> /* HATA */
void f(void) { (void)raise(SIGINT); } /* HATA */
