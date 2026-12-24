/* misracheck: minimal C99 <locale.h> used only for analysis */
#ifndef __MC_LOCALE_H
#define __MC_LOCALE_H
struct lconv { char *decimal_point; char *thousands_sep; char *grouping; char *currency_symbol; };
#ifndef NULL
#define NULL ((void *)0)
#endif
#define LC_ALL 0
#define LC_COLLATE 1
#define LC_CTYPE 2
#define LC_MONETARY 3
#define LC_NUMERIC 4
#define LC_TIME 5
char *setlocale(int category, const char *locale);
struct lconv *localeconv(void);
#endif
