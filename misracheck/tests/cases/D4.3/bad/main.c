int g;
void halt(void)
{
    g = 1;
    __asm__("nop"); /* HATA */
}
void in_if(int c)
{
    if (c != 0)
    {
        __asm__("nop"); /* HATA */
    }
}
