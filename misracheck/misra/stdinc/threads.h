/* misracheck: minimal C99 <threads.h> used only for analysis */
#ifndef __MC_THREADS_H
#define __MC_THREADS_H
typedef int thrd_t;
typedef int mtx_t;
typedef int (*thrd_start_t)(void *);
#endif
