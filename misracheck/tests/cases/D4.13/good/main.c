void bus_lock(void);
void bus_unlock(void);
int busy(void);
int f(void)
{
    int r = 0;
    bus_lock();
    if (busy() != 0)
    {
        r = -1;
    }
    bus_unlock();
    return r;
}
void only_lock(void)
{
    bus_lock();
}
