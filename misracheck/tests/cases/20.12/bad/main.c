#define AA 0xffff
#define BB(x) (x) + wow ## x /* HATA */
int wowAA = 0;
int f(void) { return BB(AA); }
