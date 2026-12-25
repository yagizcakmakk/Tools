void put(char *s);
char *g(void)
{
    char *p = "abc"; /* HATA */
    put("def"); /* HATA */
    p = "x"; /* HATA */
    return "ghi"; /* HATA */
}
