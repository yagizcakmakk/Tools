float read_f(void);
void f(void)
{
    int i;
    float x = 0.0F;
    for (i = 0; i < 10; i++) { x += 0.1F; }
    do { i++; x = read_f(); } while ((x < 1.0F) && (i < 100));
}
