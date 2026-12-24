/* misracheck: minimal C99 <inttypes.h> used only for analysis */
#ifndef __MC_INTTYPES_H
#define __MC_INTTYPES_H
#include <stdint.h>
typedef struct { intmax_t quot; intmax_t rem; } imaxdiv_t;
intmax_t imaxabs(intmax_t j);
imaxdiv_t imaxdiv(intmax_t numer, intmax_t denom);
intmax_t strtoimax(const char *nptr, char **endptr, int base);
uintmax_t strtoumax(const char *nptr, char **endptr, int base);
#define PRId8 "hhd"
#define SCNd8 "hhd"
#define PRId16 "hd"
#define SCNd16 "hd"
#define PRId32 "d"
#define SCNd32 "d"
#define PRId64 "lld"
#define SCNd64 "lld"
#define PRIi8 "hhi"
#define SCNi8 "hhi"
#define PRIi16 "hi"
#define SCNi16 "hi"
#define PRIi32 "i"
#define SCNi32 "i"
#define PRIi64 "lli"
#define SCNi64 "lli"
#define PRIo8 "hho"
#define SCNo8 "hho"
#define PRIo16 "ho"
#define SCNo16 "ho"
#define PRIo32 "o"
#define SCNo32 "o"
#define PRIo64 "llo"
#define SCNo64 "llo"
#define PRIu8 "hhu"
#define SCNu8 "hhu"
#define PRIu16 "hu"
#define SCNu16 "hu"
#define PRIu32 "u"
#define SCNu32 "u"
#define PRIu64 "llu"
#define SCNu64 "llu"
#define PRIx8 "hhx"
#define SCNx8 "hhx"
#define PRIx16 "hx"
#define SCNx16 "hx"
#define PRIx32 "x"
#define SCNx32 "x"
#define PRIx64 "llx"
#define SCNx64 "llx"
#define PRIX8 "hhX"
#define PRIX16 "hX"
#define PRIX32 "X"
#define PRIX64 "llX"
#endif
