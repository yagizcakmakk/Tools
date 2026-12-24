/* Eski projeden taşınan yardımcılar */
#ifndef LEGACY_H
#define LEGACY_H

#include <stdint.h>

extern uint32_t legacy_errors;

uint16_t legacy_checksum(const uint8_t *data, uint16_t length);
int32_t legacy_scale(int32_t value, uint8_t shift);
uint8_t legacy_mode(uint8_t flags);
int32_t legacy_limit(int32_t value);

#endif
