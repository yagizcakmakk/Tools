/* Bilinçli ihlaller içeren modül.
   Her satırdaki BEKLENEN notu, o satırda hangi kuralların bildirilmesi gerektiğini söyler. */
#include <stddef.h>
#include <string.h>
#include "command.h"

#define DIGIT(c) ((c) - '0') /* BEKLENEN: Dir 4.9 */

int32_t command_value(const char *text)
{
    int32_t value = 0;
    int i;                              /* BEKLENEN: Dir 4.6 */

    if (text == NULL)
        return -1;                      /* BEKLENEN: 15.5, 15.6 */
    if (text[0] != 'S')
    {
        return -1;                      /* BEKLENEN: 15.5 */
    }
    for (i = 1; text[i] != '\0'; i++)
    {
        if (text[i] < '0' || text[i] > '9') /* BEKLENEN: 12.1 */
        {
            return -1;                  /* BEKLENEN: 15.5 */
        }
        value = value * 10 + DIGIT(text[i]); /* BEKLENEN: 12.1 */
    }
    return value;
}

int32_t command_kind(const char *text)
{
    int32_t kind = 0;

    if (text != NULL)
    {
        switch (text[0])                /* BEKLENEN: 16.4 */
        {
            case 'S':
                kind = 1;
                break;
            case 'R':                   /* BEKLENEN: 16.3 */
                kind = 2;               /* BEKLENEN: 2.2 */
            case 'X':
                kind = 3;
                break;
        }
    }
    return kind;
}

/* NULL ve uzunluk denetimi yok */
void command_copy(char *dst, const char *text)
{
    strcpy(dst, text);                  /* BEKLENEN: 17.7 */
}

/* total sıfır olabilir */
int32_t command_percent(int32_t used, int32_t total)
{
    return (used * 100) / total;        /* BEKLENEN: Dir 4.1 */
}
