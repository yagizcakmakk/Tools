#include <stdlib.h>
void f(int *given)
{
    int *q = malloc(4U);
    free(q);
    q = malloc(8U);
    free(q);
    free(given);
    free(NULL);
}
