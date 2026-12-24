/* Kurallara uygun modül: donanım yerine geçen benzetim, basınç yavaşça yükselir. */
#include <stddef.h>
#include "adc.h"

#define ADC_CHANNELS 4U
#define ADC_STEP     100U
#define ADC_TOP      4000U

bool adc_read(uint8_t channel, uint16_t *raw)
{
    static uint16_t level = 0U;
    bool ok = false;

    if ((raw != NULL) && (channel < ADC_CHANNELS))
    {
        level = (level >= ADC_TOP) ? 0U : (uint16_t)(level + ADC_STEP);
        *raw = level;
        ok = true;
    }
    return ok;
}
