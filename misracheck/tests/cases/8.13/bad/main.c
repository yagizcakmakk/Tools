#include <stddef.h>
#include <stdint.h>
uint16_t read16(uint16_t *p) /* HATA */
{
    return *p;
}
char last(char s[], int n) /* HATA */
{
    return s[n];
}
struct pt { int x; };
int getx(struct pt *q) /* HATA */
{
    int r = 0;
    if (q != NULL) { r = q->x; }
    return r;
}
