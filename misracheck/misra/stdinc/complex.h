/* misracheck: minimal C99 <complex.h> used only for analysis */
#ifndef __MC_COMPLEX_H
#define __MC_COMPLEX_H
#define complex _Complex
#define _Complex_I ((float _Complex)1)
#define I _Complex_I
double _Complex cacos(double _Complex z);
double _Complex casin(double _Complex z);
double _Complex catan(double _Complex z);
double _Complex ccos(double _Complex z);
double _Complex csin(double _Complex z);
double _Complex ctan(double _Complex z);
double _Complex cexp(double _Complex z);
double _Complex clog(double _Complex z);
double _Complex csqrt(double _Complex z);
double _Complex conj(double _Complex z);
double _Complex cproj(double _Complex z);
double cabs(double _Complex z);
double carg(double _Complex z);
double creal(double _Complex z);
double cimag(double _Complex z);
#endif
