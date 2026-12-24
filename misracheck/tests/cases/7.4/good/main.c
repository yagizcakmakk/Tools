void put(const char *s);
const char *g(void)
{
    const char *p = "abc";
    char buf[4] = "xyz";
    put("def");
    put(buf);
    return p;
}
