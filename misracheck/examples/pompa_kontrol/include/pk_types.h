/* Ortak tipler */
#ifndef PK_TYPES_H
#define PK_TYPES_H

#include <stdint.h>

/* Projedeki bütün modüllerin döndürdüğü durum */
typedef enum
{
    PK_OK,
    PK_ERR_NULL,
    PK_ERR_RANGE,
    PK_ERR_FULL,
    PK_ERR_EMPTY,
    PK_ERR_SENSOR
} pk_status_t;

#endif
