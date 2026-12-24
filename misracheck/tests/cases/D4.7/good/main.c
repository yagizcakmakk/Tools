#include <stdio.h>
int f(const char *name)
{
    int r = -1;
    char b[4];
    FILE *p = fopen(name, "r");
    if (p != NULL)
    {
        if (fgets(b, 4, p) != NULL)
        {
            r = 0;
        }
        (void)fclose(p);
    }
    return r;
}
