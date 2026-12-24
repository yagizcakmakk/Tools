/* Kurallara uygun modül: bu dosyada hiçbir bulgu beklenmez. */
#include <stdbool.h>
#include <stddef.h>
#include "adc.h"
#include "sensor.h"

#define SENSOR_CHANNELS 4U
#define SENSOR_RAW_MAX  4095U
#define SENSOR_MBAR_MAX 10000U

pk_status_t sensor_read_mbar(uint8_t channel, uint32_t *mbar)
{
    pk_status_t status = PK_OK;
    uint16_t raw = 0U;

    if (mbar == NULL)
    {
        status = PK_ERR_NULL;
    }
    else if (channel >= SENSOR_CHANNELS)
    {
        status = PK_ERR_RANGE;
    }
    else if (!adc_read(channel, &raw))
    {
        status = PK_ERR_SENSOR;
    }
    else if (raw > SENSOR_RAW_MAX)
    {
        status = PK_ERR_SENSOR;
    }
    else
    {
        *mbar = ((uint32_t)raw * SENSOR_MBAR_MAX) / SENSOR_RAW_MAX;
    }
    return status;
}
