int g;
static void nop(void)
{
    __asm__("nop");
}
void halt(void)
{
    g = 1;
    nop();
}
