#include <stdlib.h>
void f(void *p, int (*c)(const void *a, const void *b)) { qsort(p, 1U, 4U, c); } /* HATA */
