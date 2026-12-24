int *glob;
int *f(void)
{
    int loc = 1;
    int arr[2] = { 0, 1 };
    glob = &loc; /* HATA */
    if (loc > 0) { return arr; } /* HATA */
    return &loc; /* HATA */
}
struct s { int *p; };
void g(struct s *out, int prm)
{
    out->p = &prm; /* HATA */
}
void h(void)
{
    int *p = 0;
    { int in = 1; p = &in; } /* HATA */
    (void)p;
}
