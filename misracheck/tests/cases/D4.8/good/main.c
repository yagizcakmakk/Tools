#include "dev.h"
int use(struct dev *d, struct pt *p)
{
    return dev_read(d) + p->x;
}
