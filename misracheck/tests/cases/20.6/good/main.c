#define M(A) #A
const char *a = M(
"Message 1"
);
#ifdef SW
#endif
const char *b = M(#x);
