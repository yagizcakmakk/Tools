void f(void)
{
    enum state { S_A, S_B }; /* HATA */
    (void)S_A;
}
typedef struct rec_s { int a; } rec_t; /* HATA */
rec_t r;
struct node { struct node *next; }; /* HATA */
