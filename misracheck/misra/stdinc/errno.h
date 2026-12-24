/* misracheck: minimal C99 <errno.h> used only for analysis */
#ifndef __MC_ERRNO_H
#define __MC_ERRNO_H
extern int errno;
#define errno errno
#define EDOM 33
#define ERANGE 34
#define EILSEQ 84
#define ENOENT 2
#define EINTR 4
#define EIO 5
#define ENOMEM 12
#define EINVAL 22
#endif
