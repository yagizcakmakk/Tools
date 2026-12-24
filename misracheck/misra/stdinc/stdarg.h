/* misracheck: minimal C99 <stdarg.h> used only for analysis */
#ifndef __MC_STDARG_H
#define __MC_STDARG_H
typedef __builtin_va_list va_list;
void __mc_va_start(va_list ap, ...);
void __mc_va_end(va_list ap);
void __mc_va_copy(va_list dest, va_list src);
#define va_start(ap, last) __mc_va_start(ap, last)
#define va_arg(ap, type) __builtin_va_arg(ap, type)
#define va_end(ap) __mc_va_end(ap)
#define va_copy(dest, src) __mc_va_copy(dest, src)
#endif
