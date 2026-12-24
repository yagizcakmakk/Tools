#include <errno.h>
#undef __LINE__ /* HATA */
#define _GUARD_H 1 /* HATA */
#define errno my_errno /* HATA */
#define printf my_printf /* HATA */
