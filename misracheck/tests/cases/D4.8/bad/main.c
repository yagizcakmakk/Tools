#include "dev.h"
int use(struct dev *d)
{
    return dev_read(d);
}
