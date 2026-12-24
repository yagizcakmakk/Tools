int a[3] = { [0] = 1, [1] = 2, [0] = 3 }; /* HATA */
struct s { int x; int y; };
struct s v = { .x = 1, .y = 2, .x = 3 }; /* HATA */
