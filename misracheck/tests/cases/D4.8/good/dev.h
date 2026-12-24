#ifndef DEV_H
#define DEV_H
struct dev;
struct pt { int x; };
int dev_read(struct dev *d);
#endif
