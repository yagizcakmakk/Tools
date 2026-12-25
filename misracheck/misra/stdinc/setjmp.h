/* misracheck: minimal C99 <setjmp.h> used only for analysis */
#ifndef __MC_SETJMP_H
#define __MC_SETJMP_H
typedef struct { long __mc_buf[32]; } jmp_buf[1];
int setjmp(jmp_buf env);
#define setjmp(env) setjmp(env)
void longjmp(jmp_buf env, int val);
#endif
