/* misracheck: minimal C99 <wchar.h> used only for analysis */
#ifndef __MC_WCHAR_H
#define __MC_WCHAR_H
#include <stddef.h>
typedef int wint_t;
typedef struct { int __mc_state; } mbstate_t;
#define WEOF (-1)
size_t wcslen(const wchar_t *s);
wchar_t *wcscpy(wchar_t *s1, const wchar_t *s2);
wchar_t *wcsncpy(wchar_t *s1, const wchar_t *s2, size_t n);
wchar_t *wcscat(wchar_t *s1, const wchar_t *s2);
int wcscmp(const wchar_t *s1, const wchar_t *s2);
int wcsncmp(const wchar_t *s1, const wchar_t *s2, size_t n);
wchar_t *wmemcpy(wchar_t *s1, const wchar_t *s2, size_t n);
int wprintf(const wchar_t *format, ...);
long wcstol(const wchar_t *nptr, wchar_t **endptr, int base);
double wcstod(const wchar_t *nptr, wchar_t **endptr);
#endif
