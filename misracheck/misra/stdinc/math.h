/* misracheck: minimal C99 <math.h> used only for analysis */
#ifndef __MC_MATH_H
#define __MC_MATH_H
typedef float float_t;
typedef double double_t;
#define HUGE_VAL (1e308 * 10.0)
#define HUGE_VALF (1e38F * 10.0F)
#define INFINITY (1e38F * 10.0F)
#define NAN (0.0F / 0.0F)
#define FP_NAN 0
#define FP_INFINITE 1
#define FP_ZERO 2
#define FP_SUBNORMAL 3
#define FP_NORMAL 4
#define MATH_ERRNO 1
#define MATH_ERREXCEPT 2
#define math_errhandling 1
int __mc_fpclassify(double x);
#define fpclassify(x) __mc_fpclassify(x)
int __mc_isfinite(double x);
#define isfinite(x) __mc_isfinite(x)
int __mc_isinf(double x);
#define isinf(x) __mc_isinf(x)
int __mc_isnan(double x);
#define isnan(x) __mc_isnan(x)
int __mc_isnormal(double x);
#define isnormal(x) __mc_isnormal(x)
int __mc_signbit(double x);
#define signbit(x) __mc_signbit(x)
int __mc_isgreater(double x, double y);
#define isgreater(x, y) __mc_isgreater((x), (y))
int __mc_isgreaterequal(double x, double y);
#define isgreaterequal(x, y) __mc_isgreaterequal((x), (y))
int __mc_isless(double x, double y);
#define isless(x, y) __mc_isless((x), (y))
int __mc_islessequal(double x, double y);
#define islessequal(x, y) __mc_islessequal((x), (y))
int __mc_islessgreater(double x, double y);
#define islessgreater(x, y) __mc_islessgreater((x), (y))
int __mc_isunordered(double x, double y);
#define isunordered(x, y) __mc_isunordered((x), (y))
double acos(double x);
double asin(double x);
double atan(double x);
double cos(double x);
double sin(double x);
double tan(double x);
double acosh(double x);
double asinh(double x);
double atanh(double x);
double cosh(double x);
double sinh(double x);
double tanh(double x);
double exp(double x);
double exp2(double x);
double expm1(double x);
double log(double x);
double log10(double x);
double log1p(double x);
double log2(double x);
double logb(double x);
double cbrt(double x);
double fabs(double x);
double sqrt(double x);
double erf(double x);
double erfc(double x);
double lgamma(double x);
double tgamma(double x);
double ceil(double x);
double floor(double x);
double nearbyint(double x);
double rint(double x);
double round(double x);
double trunc(double x);
double atan2(double x, double y);
double hypot(double x, double y);
double pow(double x, double y);
double fmod(double x, double y);
double remainder(double x, double y);
double copysign(double x, double y);
double nextafter(double x, double y);
double fdim(double x, double y);
double fmax(double x, double y);
double fmin(double x, double y);
double frexp(double value, int *exp);
double ldexp(double x, int exp);
double modf(double value, double *iptr);
double scalbn(double x, int n);
int ilogb(double x);
long lrint(double x);
long long llrint(double x);
long lround(double x);
long long llround(double x);
double fma(double x, double y, double z);
double nan(const char *tagp);
double remquo(double x, double y, int *quo);
float acosf(float x);
float asinf(float x);
float atanf(float x);
float cosf(float x);
float sinf(float x);
float tanf(float x);
float acoshf(float x);
float asinhf(float x);
float atanhf(float x);
float coshf(float x);
float sinhf(float x);
float tanhf(float x);
float expf(float x);
float exp2f(float x);
float expm1f(float x);
float logf(float x);
float log10f(float x);
float log1pf(float x);
float log2f(float x);
float logbf(float x);
float cbrtf(float x);
float fabsf(float x);
float sqrtf(float x);
float erff(float x);
float erfcf(float x);
float lgammaf(float x);
float tgammaf(float x);
float ceilf(float x);
float floorf(float x);
float nearbyintf(float x);
float rintf(float x);
float roundf(float x);
float truncf(float x);
float atan2f(float x, float y);
float hypotf(float x, float y);
float powf(float x, float y);
float fmodf(float x, float y);
float remainderf(float x, float y);
float copysignf(float x, float y);
float nextafterf(float x, float y);
float fdimf(float x, float y);
float fmaxf(float x, float y);
float fminf(float x, float y);
float frexpf(float value, int *exp);
float ldexpf(float x, int exp);
float modff(float value, float *iptr);
float scalbnf(float x, int n);
int ilogbf(float x);
long lrintf(float x);
long long llrintf(float x);
long lroundf(float x);
long long llroundf(float x);
float fmaf(float x, float y, float z);
float nanf(const char *tagp);
float remquof(float x, float y, int *quo);
long double acosl(long double x);
long double asinl(long double x);
long double atanl(long double x);
long double cosl(long double x);
long double sinl(long double x);
long double tanl(long double x);
long double acoshl(long double x);
long double asinhl(long double x);
long double atanhl(long double x);
long double coshl(long double x);
long double sinhl(long double x);
long double tanhl(long double x);
long double expl(long double x);
long double exp2l(long double x);
long double expm1l(long double x);
long double logl(long double x);
long double log10l(long double x);
long double log1pl(long double x);
long double log2l(long double x);
long double logbl(long double x);
long double cbrtl(long double x);
long double fabsl(long double x);
long double sqrtl(long double x);
long double erfl(long double x);
long double erfcl(long double x);
long double lgammal(long double x);
long double tgammal(long double x);
long double ceill(long double x);
long double floorl(long double x);
long double nearbyintl(long double x);
long double rintl(long double x);
long double roundl(long double x);
long double truncl(long double x);
long double atan2l(long double x, long double y);
long double hypotl(long double x, long double y);
long double powl(long double x, long double y);
long double fmodl(long double x, long double y);
long double remainderl(long double x, long double y);
long double copysignl(long double x, long double y);
long double nextafterl(long double x, long double y);
long double fdiml(long double x, long double y);
long double fmaxl(long double x, long double y);
long double fminl(long double x, long double y);
long double frexpl(long double value, int *exp);
long double ldexpl(long double x, int exp);
long double modfl(long double value, long double *iptr);
long double scalbnl(long double x, int n);
int ilogbl(long double x);
long lrintl(long double x);
long long llrintl(long double x);
long lroundl(long double x);
long long llroundl(long double x);
long double fmal(long double x, long double y, long double z);
long double nanl(const char *tagp);
long double remquol(long double x, long double y, int *quo);
#endif
