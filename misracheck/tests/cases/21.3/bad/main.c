#include <stdlib.h>
void *f(void) { return calloc(1U, 2U); } /* HATA */
void g(void *p) { free(p); } /* HATA */
void *h(void *p) { return realloc(p, 2U); } /* HATA */
