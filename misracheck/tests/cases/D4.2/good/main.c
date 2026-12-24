void halt(void)
{
    /* one cycle delay required by the watchdog */
    __asm__("nop");
}
