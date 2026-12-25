#ifndef DEV_H
#define DEV_H
struct dev /* HATA */
{
    int reg;
};
int dev_read(struct dev *d);
#endif
