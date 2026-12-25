#define AA 0xffff
#define BB(x) (x) + wow ## x
#define CC(x) #x
int wow1 = 0;
int f(void) { return BB(1); }
const char *s = CC(AA);
