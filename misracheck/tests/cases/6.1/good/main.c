#include <stdint.h>
#include <stdbool.h>
struct s
{
    unsigned int a : 2;
    signed int b : 3;
    uint8_t c : 4;
    bool d : 1;
    int not_a_bitfield;
};
