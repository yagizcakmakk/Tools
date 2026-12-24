/* GCC: struct members are packed without padding, see compiler manual 6.62 */
#pragma pack(1)
typedef struct { char a; int b; } rec_t;
#pragma pack() /* restore the default packing */
