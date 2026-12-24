static int x;
extern int x; /* HATA */
static int f(void);
int f(void) /* HATA */
{
    return x;
}
