#define SQUARE(x) ((x) * (x)) /* HATA */
#define LOG(m) do { put(m); } while (0) /* HATA */
void put(int m);
int f(int a)
{
    LOG(a);
    return SQUARE(a);
}
