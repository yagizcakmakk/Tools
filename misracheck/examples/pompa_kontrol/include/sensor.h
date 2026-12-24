/* Basınç algılayıcısı */
#ifndef SENSOR_H
#define SENSOR_H

#include <stdint.h>
#include "pk_types.h"

/* Basıncı milibar olarak okur */
pk_status_t sensor_read_mbar(uint8_t channel, uint32_t *mbar);

#endif
