void f(void)
{
    float x;
    for (x = 0.0F; x < 1.0F; x += 0.1F) { } /* HATA */
    while (x > 0.0F) { x -= 0.1F; } /* HATA */
}
