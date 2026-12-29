/**
 * @file  timing.c
 * @brief Counts the instructions of every eecAppStep call in QEMU (-icount shift=6). Not part of the delivery.
 *
 * With shift=6 one instruction takes 64 ns of virtual time. The SysTick timer of the machine runs with 25 MHz, that is
 * 1.6 ticks for one instruction. The linker option --wrap=eecAppStep puts this function between the tests and the library.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "eec_app.h"

#define SYSTICK_CONTROL (*(volatile uint32_t *)0xE000E010U)
#define SYSTICK_RELOAD (*(volatile uint32_t *)0xE000E014U)
#define SYSTICK_VALUE (*(volatile uint32_t *)0xE000E018U)
#define SYSTICK_MAX 0xFFFFFFU

void __real_eecAppStep(eecApp_t *app, const eecInputs_t *inputs, eecOutputs_t *outputs);
void __wrap_eecAppStep(eecApp_t *app, const eecInputs_t *inputs, eecOutputs_t *outputs);

static uint32_t ticksMax;
static uint32_t calls;

static uint32_t elapsed(uint32_t start)
{
    return (start - SYSTICK_VALUE) & SYSTICK_MAX;
}

/* Prints instructions: 40 ns per tick, 64 ns per instruction */
static void printResult(void)
{
    uint32_t start    = SYSTICK_VALUE;
    uint32_t overhead = elapsed(start);

    printf("calls %lu, most instructions in one call %lu\n", (unsigned long)calls,
           (unsigned long)(((ticksMax - overhead) * 40U + 63U) / 64U));
}

void __wrap_eecAppStep(eecApp_t *app, const eecInputs_t *inputs, eecOutputs_t *outputs)
{
    uint32_t start;
    uint32_t ticks;

    if (calls == 0U)
    {
        SYSTICK_RELOAD  = SYSTICK_MAX;
        SYSTICK_VALUE   = 0U;
        SYSTICK_CONTROL = 5U; /* On, processor clock, no interrupt */
        (void)atexit(printResult);
    }
    calls++;
    start = SYSTICK_VALUE;
    __real_eecAppStep(app, inputs, outputs);
    ticks    = elapsed(start);
    ticksMax = (ticks > ticksMax) ? ticks : ticksMax;
}
