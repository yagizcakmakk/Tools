/* Analog giriş sürücüsü (bu örnekte benzetim) */
#ifndef ADC_H
#define ADC_H

#include <stdbool.h>
#include <stdint.h>

/* Başarısızsa false döner ve raw değişmez */
bool adc_read(uint8_t channel, uint16_t *raw);

#endif
