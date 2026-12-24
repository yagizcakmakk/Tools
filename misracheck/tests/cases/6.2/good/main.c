#include <stdbool.h>
struct s
{
    unsigned int a : 1;
    signed int b : 2;
    signed int : 1;
    bool c : 1;
};
