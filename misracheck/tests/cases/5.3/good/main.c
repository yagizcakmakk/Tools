struct s { int count; };
void g(void)
{
    int later = 1;
    (void)later;
}
int later;
int count;
void f(void)
{
    { int i = 0; (void)i; }
    { int i = 1; (void)i; }
}
int h(struct s *p) { return p->count; }
