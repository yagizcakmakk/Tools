#define M(A) #A
const char *a = M(
#ifdef SW /* HATA */
"Message 1"
#else /* HATA */
"Message 2"
#endif /* HATA */
);
