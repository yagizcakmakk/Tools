#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int table[10];
int f(void)
{
    int i = 0;
    (void)scanf("%d", &i);
    return table[i]; /* HATA */
}
int main(int argc, char *argv[])
{
    char b[8];
    (void)argc;
    (void)strcpy(b, argv[1]); /* HATA */
    return (int)b[0];
}
