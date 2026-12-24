/* Seri hattan gelen metin komutları */
#ifndef COMMAND_H
#define COMMAND_H

#include <stdint.h>

/* "S123" biçimindeki komuttan sayıyı okur, hatada -1 döner */
int32_t command_value(const char *text);

/* Komutun türü: 0 yok, 1 ayar, 2 okuma, 3 durdurma */
int32_t command_kind(const char *text);

/* Komut adını dst içine kopyalar */
void command_copy(char *dst, const char *text);

/* Yüzde olarak doluluk */
int32_t command_percent(int32_t used, int32_t total);

#endif
