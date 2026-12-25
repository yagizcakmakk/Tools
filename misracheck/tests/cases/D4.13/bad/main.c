void bus_lock(void);
void bus_unlock(void);
int busy(void);
int f(void)
{
    int r = 0;
    bus_lock(); /* HATA */
    if (busy() != 0)
    {
        return -1;
    }
    bus_unlock();
    return r;
}
void g(void)
{
    bus_unlock(); /* HATA */
    bus_lock();
    bus_unlock();
}
