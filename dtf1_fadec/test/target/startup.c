/**
 * @file  startup.c
 * @brief Start of the test program in QEMU (machine mps2-an500, Cortex-M7). Not part of the delivery.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

/* Semihosting call: read the command line that QEMU was started with */
#define SYS_GET_CMDLINE 0x15

extern uint32_t stackTop[]; /* Linker script */
extern char     bssStart[];
extern char     bssEnd[];
extern int      main(int argc, char *argv[]);
extern void     initialise_monitor_handles(void);
extern void     _exit(int code);
void            resetHandler(void);
void            faultHandler(void);
void            startTests(void);
void            _init(void);
void            _fini(void);

__attribute__((section(".vectors"), used)) static const uintptr_t vectors[16] = {
    (uintptr_t)stackTop,     (uintptr_t)resetHandler, (uintptr_t)faultHandler, (uintptr_t)faultHandler,
    (uintptr_t)faultHandler, (uintptr_t)faultHandler, (uintptr_t)faultHandler};

/* Switches the FPU on (CPACR, CP10 and CP11). No floating point register is used before */
__attribute__((naked)) void resetHandler(void)
{
    __asm volatile("ldr r0, =0xE000ED88\n"
                   "ldr r1, [r0]\n"
                   "orr r1, r1, #0xF00000\n"
                   "str r1, [r0]\n"
                   "dsb\n"
                   "isb\n"
                   "b startTests\n");
}

/* An access fault or an undefined instruction ends the test run */
void faultHandler(void)
{
    _exit(99);
}

/* newlib calls both, there is nothing to do */
void _init(void)
{
}

void _fini(void)
{
}

static int semihost(int operation, void *argument)
{
    register int   r0 __asm("r0") = operation;
    register void *r1 __asm("r1") = argument;

    __asm volatile("bkpt 0xAB" : "+r"(r0) : "r"(r1) : "memory");
    return r0;
}

/* The only argument is the last word of the command line: llr or hlr */
void startTests(void)
{
    static char line[200];
    struct
    {
        char *text;
        int   size;
    } request    = {line, (int)sizeof(line)};
    char *argv[] = {line, NULL};
    int   argc   = 1;

    memset(bssStart, 0, (size_t)(bssEnd - bssStart));
    initialise_monitor_handles();
    if (semihost(SYS_GET_CMDLINE, &request) == 0)
    {
        argv[1] = strrchr(line, ' ');
        if (argv[1] != NULL)
        {
            argv[1]++;
            argc = 2;
        }
    }
    exit(main(argc, argv));
}
