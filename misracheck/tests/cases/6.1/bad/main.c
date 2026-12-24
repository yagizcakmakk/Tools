typedef int plain_t;
struct s
{
    int a : 2; /* HATA */
    plain_t b : 3; /* HATA */
    char c : 4; /* HATA */
};
