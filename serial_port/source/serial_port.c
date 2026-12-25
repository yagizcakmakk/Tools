/**
 * @file  serial_port.c
 * @brief Serial port packet layer: builds, sends, receives and checks packets.
 */
#include "serial_port.h"
#include "serial_port_config.h"

#include <stddef.h>

#define LENGTH_OFFSET   (SERIAL_PORT_HEADER_SIZE)                               /* Position of the length field in a packet */
#define DATA_OFFSET     (LENGTH_OFFSET + SERIAL_PORT_LENGTH_SIZE)               /* Position of the data in a packet */
#define PACKET_SIZE_MAX (SERIAL_PORT_DATA_SIZE_MAX + SERIAL_PORT_OVERHEAD_SIZE) /* Longest packet of all ports in bytes */

/* Field that is being received. The values differ from each other in at least 8 bits, so a bit error is no other state. */
#define STATE_HEADER (0x55AAU) /* Searching for the header */
#define STATE_LENGTH (0xAA55U) /* Receiving the length field */
#define STATE_DATA   (0x5AA5U) /* Receiving the data */
#define STATE_CRC    (0xA55AU) /* Receiving the CRC field */
#define STATE_NONE   (0x0000U) /* Not a state: the byte cannot be stored */

#define AREAS_PER_PORT (3U)                                           /* Buffers of a port: txBuffer, rxBuffer and rxData */
#define AREA_COUNT     (1U + (AREAS_PER_PORT * SERIAL_PORT_ID_COUNT)) /* The object and the buffers of all ports */

/* Part of the memory: start .. start + size - 1 */
typedef struct
{
    uintptr_t start; /* First address */
    uintptr_t size;  /* Number of bytes */
} memoryArea_t;

static serialPortStatus_t checkConfig(const serialPort_t *port, const serialPortConfig_t *config);
static serialPortStatus_t checkSizes(const serialPortConfig_t *config);
static serialPortStatus_t checkMemory(const serialPort_t *port, const serialPortConfig_t *config);
static void setAreas(memoryArea_t *areas, const serialPortConfig_t *config);
static const serialPortConfig_t *getConfig(const serialPort_t *port);
static void copyBytes(uint8_t *destination, const uint8_t *source, uint32_t size);
static void writeField(uint8_t *field, uint32_t size, serialPortByteOrder_t byteOrder, uint32_t value);
static uint32_t readField(const uint8_t *field, uint32_t size, serialPortByteOrder_t byteOrder);
static uint32_t buildPacket(const serialPortConfig_t *config, const uint8_t *data, uint16_t length);
static void clearFlags(serialPortFlags_t *flags);
static void updateCommError(serialPortFlags_t *flags);
static void mirrorFlags(serialPort_t *port);
static uint32_t getWrongFlagBits(const serialPort_t *port);
static void setUnreadLength(serialPort_t *port, uint32_t length);
static void restartParser(serialPort_t *port);
static void readBytes(serialPort_t *port, const serialPortConfig_t *config);
static void parseByte(serialPort_t *port, const serialPortConfig_t *config, uint8_t data);
static void parseHeader(serialPort_t *port, const serialPortConfig_t *config);
static void parseLength(serialPort_t *port, const serialPortConfig_t *config);
static void parseData(serialPort_t *port);
static void parseCrc(serialPort_t *port, const serialPortConfig_t *config);
static void keepData(serialPort_t *port, const serialPortConfig_t *config, uint32_t length);
static void updateTimeout(serialPort_t *port, const serialPortConfig_t *config);
static serialPortStatus_t takeData(serialPort_t *port, const serialPortConfig_t *config, uint8_t *data, uint32_t dataSize,
                                   uint16_t *length);

serialPortStatus_t serialPortInit(serialPort_t *port, const serialPortConfig_t *config)
{
    serialPortStatus_t status; /* Return value */

    /* SP-05, SP-06, SP-15 */
    if ((port == NULL) || (config == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        status              = checkConfig(port, config);
        port->isInitialized = (status == SERIAL_PORT_OK) ? SERIAL_PORT_TRUE : SERIAL_PORT_FALSE;
        port->config        = config;
        port->configMirror  = config;
        clearFlags(&port->flags);
        mirrorFlags(port);
        setUnreadLength(port, 0U);
        restartParser(port);
        port->callsWithoutPacket = 0U;
        port->callsInPacket      = 0U;
    }

    return status;
}

serialPortStatus_t serialPortSend(const serialPort_t *port, const uint8_t *data, uint16_t length)
{
    serialPortStatus_t        status;     /* Return value */
    const serialPortConfig_t *config;     /* Settings of the port, NULL if it cannot be used */
    uint32_t                  packetSize; /* Size of the packet in bytes @range 10 .. SERIAL_PORT_DATA_SIZE_MAX + 9 */

    /* SP-15, SP-17, SP-18, SP-19 */
    if ((port == NULL) || (data == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        config = getConfig(port);

        if (config == NULL)
        {
            status = SERIAL_PORT_ERROR_NOT_INITIALIZED;
        }
        else if ((length == 0U) || (((uint32_t)length + SERIAL_PORT_OVERHEAD_SIZE) > config->txBufferSize))
        {
            status = SERIAL_PORT_ERROR_TX_LENGTH;
        }
        else
        {
            packetSize = buildPacket(config, data, length);

            if (serialPortConfigSend(config->id, config->txBuffer, packetSize) == SERIAL_PORT_TRUE)
            {
                status = SERIAL_PORT_OK;
            }
            else
            {
                status = SERIAL_PORT_ERROR_TX_HARDWARE;
            }
        }
    }

    return status;
}

serialPortStatus_t serialPortReceive(serialPort_t *port)
{
    serialPortStatus_t        status; /* Return value */
    const serialPortConfig_t *config; /* Settings of the port, NULL if it cannot be used */

    /* SP-15, SP-20, SP-21 */
    if (port == NULL)
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        clearFlags(&port->flags);
        config = getConfig(port);

        if (config == NULL)
        {
            port->flags.stateError = SERIAL_PORT_TRUE;
            status                 = SERIAL_PORT_ERROR_NOT_INITIALIZED;
        }
        else
        {
            readBytes(port, config);
            updateTimeout(port, config);
            status = SERIAL_PORT_OK;
        }

        updateCommError(&port->flags);
        mirrorFlags(port);
    }

    return status;
}

serialPortStatus_t serialPortGetFlags(const serialPort_t *port, serialPortFlags_t *flags)
{
    serialPortStatus_t status; /* Return value */

    /* SP-48 */
    if ((port == NULL) || (flags == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        *flags = port->flags;

        if (getWrongFlagBits(port) != 0U)
        {
            flags->dataValid  = SERIAL_PORT_FALSE;
            flags->commError  = SERIAL_PORT_TRUE;
            flags->stateError = SERIAL_PORT_TRUE;
        }

        status = SERIAL_PORT_OK;
    }

    return status;
}

serialPortStatus_t serialPortReadData(serialPort_t *port, uint8_t *data, uint32_t dataSize, uint16_t *length)
{
    serialPortStatus_t        status; /* Return value */
    const serialPortConfig_t *config; /* Settings of the port, NULL if it cannot be used */

    /* SP-15, SP-40 */
    if ((port == NULL) || (data == NULL) || (length == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        config = getConfig(port);

        if (config == NULL)
        {
            status = SERIAL_PORT_ERROR_NOT_INITIALIZED;
        }
        else
        {
            status = takeData(port, config, data, dataSize, length);
        }
    }

    return status;
}

/**
 * @brief Checks all settings (SP-07, SP-08, SP-10).
 * @param[in] port    Object that will use the settings
 * @param[in] config  Settings to check
 * @return SERIAL_PORT_OK, or the first error found
 */
static serialPortStatus_t checkConfig(const serialPort_t *port, const serialPortConfig_t *config)
{
    serialPortStatus_t status; /* Return value */

    if ((config->txBuffer == NULL) || (config->rxBuffer == NULL) || (config->rxData == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else if (config->id >= SERIAL_PORT_ID_COUNT)
    {
        status = SERIAL_PORT_ERROR_ID;
    }
    else if ((config->byteOrder != SERIAL_PORT_MSB_FIRST) && (config->byteOrder != SERIAL_PORT_LSB_FIRST))
    {
        status = SERIAL_PORT_ERROR_BYTE_ORDER;
    }
    else
    {
        status = checkSizes(config);

        if (status == SERIAL_PORT_OK)
        {
            status = checkMemory(port, config);
        }
    }

    return status;
}

/**
 * @brief Checks the sizes in the settings (SP-11 .. SP-14).
 *
 * The upper limits make sure that all loops over a packet end after at most
 * PACKET_SIZE_MAX steps, and that data from rxBuffer always fits into rxData.
 *
 * @param[in] config  Settings to check
 * @return SERIAL_PORT_OK, or the first error found
 */
static serialPortStatus_t checkSizes(const serialPortConfig_t *config)
{
    const uint32_t     longestPacket = (uint32_t)config->rxLengthMax + SERIAL_PORT_OVERHEAD_SIZE; /* @range 9 .. 65544 */
    serialPortStatus_t status;                                                                    /* Return value */

    if ((config->txBufferSize <= SERIAL_PORT_OVERHEAD_SIZE) || (config->txBufferSize > PACKET_SIZE_MAX))
    {
        status = SERIAL_PORT_ERROR_TX_BUFFER_SIZE;
    }
    else if ((config->rxLengthMin == 0U) || (config->rxLengthMin > config->rxLengthMax))
    {
        status = SERIAL_PORT_ERROR_RX_LENGTH_RANGE;
    }
    else if ((config->rxBufferSize < longestPacket) || (config->rxBufferSize > PACKET_SIZE_MAX))
    {
        status = SERIAL_PORT_ERROR_RX_BUFFER_SIZE;
    }
    else if (config->rxDataSize < (config->rxBufferSize - SERIAL_PORT_OVERHEAD_SIZE))
    {
        status = SERIAL_PORT_ERROR_RX_DATA_SIZE;
    }
    else
    {
        status = SERIAL_PORT_OK;
    }

    return status;
}

/**
 * @brief Checks that the object, its buffers and the buffers of all other ports share no memory (SP-09).
 * @param[in] port    Object that will use the settings
 * @param[in] config  Settings to check, used instead of the settings with the same id in serialPortConfigTable
 * @return SERIAL_PORT_OK or SERIAL_PORT_ERROR_BUFFER_OVERLAP
 */
static serialPortStatus_t checkMemory(const serialPort_t *port, const serialPortConfig_t *config)
{
    serialPortStatus_t status = SERIAL_PORT_OK; /* Return value */
    memoryArea_t       areas[AREA_COUNT];       /* Memory of the object and of all buffers */
    uint32_t           id;                      /* Port number */
    uint32_t           i;                       /* Index of an area */
    uint32_t           k;                       /* Index of an area in front of it */

    areas[0].start = (uintptr_t)port;
    areas[0].size  = sizeof(*port);

    for (id = 0U; id < SERIAL_PORT_ID_COUNT; id++)
    {
        setAreas(&areas[1U + (AREAS_PER_PORT * id)], (id == config->id) ? config : &serialPortConfigTable[id]);
    }

    for (i = 0U; i < AREA_COUNT; i++)
    {
        if (areas[i].size > (UINTPTR_MAX - areas[i].start))
        {
            status = SERIAL_PORT_ERROR_BUFFER_OVERLAP; /* start + size wraps around */
        }

        for (k = 0U; k < i; k++)
        {
            if ((areas[i].start < (areas[k].start + areas[k].size)) && (areas[k].start < (areas[i].start + areas[i].size)))
            {
                status = SERIAL_PORT_ERROR_BUFFER_OVERLAP;
            }
        }
    }

    return status;
}

/**
 * @brief Describes the memory of the three buffers of a port (SP-09).
 * @param[out] areas   Receives AREAS_PER_PORT areas @range not NULL
 * @param[in]  config  Settings of the port
 */
static void setAreas(memoryArea_t *areas, const serialPortConfig_t *config)
{
    areas[0].start = (uintptr_t)config->txBuffer;
    areas[0].size  = config->txBufferSize;
    areas[1].start = (uintptr_t)config->rxBuffer;
    areas[1].size  = config->rxBufferSize;
    areas[2].start = (uintptr_t)config->rxData;
    areas[2].size  = config->rxDataSize;
}

/**
 * @brief Returns the settings if the port can be used. Called once in every interface function (SP-15, SP-43).
 * @param[in] port  Serial port object
 * @return Settings, or NULL if serialPortInit() has not succeeded or if the address of the settings has a bit error
 */
static const serialPortConfig_t *getConfig(const serialPort_t *port)
{
    const serialPortConfig_t *config = port->config;       /* Address to check */
    const serialPortConfig_t *mirror = port->configMirror; /* Second copy */

    return ((port->isInitialized == SERIAL_PORT_TRUE) && (config == mirror)) ? config : NULL;
}

/**
 * @brief Copies bytes (SP-16, SP-27, SP-39).
 * @param[out] destination  Address to copy to @range not NULL
 * @param[in]  source       Address to copy from @range not NULL
 * @param[in]  size         Number of bytes @range 0 .. SERIAL_PORT_DATA_SIZE_MAX
 */
static void copyBytes(uint8_t *destination, const uint8_t *source, uint32_t size)
{
    uint32_t i; /* Index of the byte */

    for (i = 0U; i < size; i++)
    {
        destination[i] = source[i];
    }
}

/**
 * @brief Writes a number into a packet field (SP-03).
 * @param[out] field      First byte of the field @range not NULL
 * @param[in]  size       Size of the field in bytes @range 1 .. 4
 * @param[in]  byteOrder  Byte order of the field
 * @param[in]  value      Number to write
 */
static void writeField(uint8_t *field, uint32_t size, serialPortByteOrder_t byteOrder, uint32_t value)
{
    uint32_t remaining = value; /* Part of the number that is not written yet */
    uint32_t i;                 /* Number of bytes written @range 0 .. 4 */

    for (i = 0U; i < size; i++)
    {
        field[(byteOrder == SERIAL_PORT_LSB_FIRST) ? i : ((size - 1U) - i)] = (uint8_t)(remaining & 0xFFU);
        remaining >>= 8U;
    }
}

/**
 * @brief Reads a number from a packet field (SP-03).
 * @param[in] field      First byte of the field @range not NULL
 * @param[in] size       Size of the field in bytes @range 1 .. 4
 * @param[in] byteOrder  Byte order of the field
 * @return Number in the field
 */
static uint32_t readField(const uint8_t *field, uint32_t size, serialPortByteOrder_t byteOrder)
{
    uint32_t value = 0U; /* Return value */
    uint32_t i;          /* Number of bytes read @range 0 .. 4 */

    for (i = 0U; i < size; i++)
    {
        value = (value << 8U) | (uint32_t)field[(byteOrder == SERIAL_PORT_LSB_FIRST) ? ((size - 1U) - i) : i];
    }

    return value;
}

/**
 * @brief Builds a packet in txBuffer (SP-01 .. SP-04, SP-16).
 * @param[in] config  Settings of the port
 * @param[in] data    Data of the packet @range not NULL
 * @param[in] length  Number of data bytes @range 1 .. txBufferSize - 9
 * @return Size of the packet in bytes
 */
static uint32_t buildPacket(const serialPortConfig_t *config, const uint8_t *data, uint16_t length)
{
    const uint32_t crcOffset = DATA_OFFSET + (uint32_t)length; /* Position of the CRC @range 6 .. txBufferSize - 4 */
    uint8_t       *packet    = config->txBuffer;               /* First byte of the packet @range not NULL */
    uint32_t       crc;                                        /* CRC of the packet */

    copyBytes(packet, config->txHeader, SERIAL_PORT_HEADER_SIZE);
    writeField(&packet[LENGTH_OFFSET], SERIAL_PORT_LENGTH_SIZE, config->byteOrder, length);
    copyBytes(&packet[DATA_OFFSET], data, length);
    crc = serialPortConfigCalculateCrc(config->id, 0U, packet, crcOffset);
    writeField(&packet[crcOffset], SERIAL_PORT_CRC_SIZE, config->byteOrder, crc);

    return crcOffset + SERIAL_PORT_CRC_SIZE;
}

/**
 * @brief Sets all flags to SERIAL_PORT_FALSE (SP-05, SP-21).
 * @param[out] flags  Flags to clear @range not NULL
 */
static void clearFlags(serialPortFlags_t *flags)
{
    flags->dataValid     = SERIAL_PORT_FALSE;
    flags->commError     = SERIAL_PORT_FALSE;
    flags->noiseError    = SERIAL_PORT_FALSE;
    flags->lengthError   = SERIAL_PORT_FALSE;
    flags->crcError      = SERIAL_PORT_FALSE;
    flags->timeoutError  = SERIAL_PORT_FALSE;
    flags->overrunError  = SERIAL_PORT_FALSE;
    flags->hardwareError = SERIAL_PORT_FALSE;
    flags->stateError    = SERIAL_PORT_FALSE;
}

/**
 * @brief Sets commError if there is any other error (SP-31).
 * @param[in,out] flags  Flags of this call @range not NULL
 */
static void updateCommError(serialPortFlags_t *flags)
{
    uint32_t errors; /* Bits that differ from SERIAL_PORT_FALSE, 0 if there is no error */

    errors  = (uint32_t)flags->noiseError ^ SERIAL_PORT_FALSE;
    errors |= (uint32_t)flags->lengthError ^ SERIAL_PORT_FALSE;
    errors |= (uint32_t)flags->crcError ^ SERIAL_PORT_FALSE;
    errors |= (uint32_t)flags->timeoutError ^ SERIAL_PORT_FALSE;
    errors |= (uint32_t)flags->overrunError ^ SERIAL_PORT_FALSE;
    errors |= (uint32_t)flags->hardwareError ^ SERIAL_PORT_FALSE;
    errors |= (uint32_t)flags->stateError ^ SERIAL_PORT_FALSE;

    flags->commError = (errors != 0U) ? SERIAL_PORT_TRUE : SERIAL_PORT_FALSE;
}

/**
 * @brief Writes the mirror of the flags (SP-48).
 * @param[in,out] port  Serial port object
 */
static void mirrorFlags(serialPort_t *port)
{
    const serialPortFlags_t *flags = &port->flags; /* Flags of this call @range not NULL */

    port->flagsMirror.dataValid     = (uint16_t)~flags->dataValid;
    port->flagsMirror.commError     = (uint16_t)~flags->commError;
    port->flagsMirror.noiseError    = (uint16_t)~flags->noiseError;
    port->flagsMirror.lengthError   = (uint16_t)~flags->lengthError;
    port->flagsMirror.crcError      = (uint16_t)~flags->crcError;
    port->flagsMirror.timeoutError  = (uint16_t)~flags->timeoutError;
    port->flagsMirror.overrunError  = (uint16_t)~flags->overrunError;
    port->flagsMirror.hardwareError = (uint16_t)~flags->hardwareError;
    port->flagsMirror.stateError    = (uint16_t)~flags->stateError;
}

/**
 * @brief Compares the flags with their mirror (SP-48).
 * @param[in] port  Serial port object
 * @return Bits that differ in any of the flags, 0 if there are none
 */
static uint32_t getWrongFlagBits(const serialPort_t *port)
{
    const serialPortFlags_t *flags = &port->flags; /* Flags of the last call @range not NULL */
    uint32_t                 equalBits;            /* Bits that are inverted in all mirrors @range 0 .. 0xFFFF */

    equalBits  = (uint32_t)flags->dataValid ^ port->flagsMirror.dataValid;
    equalBits &= (uint32_t)flags->commError ^ port->flagsMirror.commError;
    equalBits &= (uint32_t)flags->noiseError ^ port->flagsMirror.noiseError;
    equalBits &= (uint32_t)flags->lengthError ^ port->flagsMirror.lengthError;
    equalBits &= (uint32_t)flags->crcError ^ port->flagsMirror.crcError;
    equalBits &= (uint32_t)flags->timeoutError ^ port->flagsMirror.timeoutError;
    equalBits &= (uint32_t)flags->overrunError ^ port->flagsMirror.overrunError;
    equalBits &= (uint32_t)flags->hardwareError ^ port->flagsMirror.hardwareError;
    equalBits &= (uint32_t)flags->stateError ^ port->flagsMirror.stateError;

    return equalBits ^ 0xFFFFU;
}

/**
 * @brief Writes the number of unread bytes in rxData and its mirror (SP-39, SP-45).
 * @param[in,out] port    Serial port object
 * @param[in]     length  Number of bytes, 0 for none @range 0 .. rxLengthMax
 */
static void setUnreadLength(serialPort_t *port, uint32_t length)
{
    port->unreadLength       = length;
    port->unreadLengthMirror = ~length;
}

/**
 * @brief Drops the packet being received and starts to search for the next header (SP-23).
 * @param[in,out] port  Serial port object
 */
static void restartParser(serialPort_t *port)
{
    port->rxState = STATE_HEADER;
    port->rxCount = 0U;
}

/**
 * @brief Handles at most SERIAL_PORT_READ_LIMIT waiting bytes and errors (SP-22, SP-28, SP-38).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 */
static void readBytes(serialPort_t *port, const serialPortConfig_t *config)
{
    uint16_t       events[SERIAL_PORT_READ_LIMIT];                      /* Received bytes and errors */
    const uint32_t count = serialPortConfigReceive(config->id, events); /* Number of events @range 0 .. SERIAL_PORT_READ_LIMIT */
    uint32_t       i;                                                   /* Index of the event */

    for (i = 0U; i < count; i++)
    {
        if (events[i] <= SERIAL_PORT_BYTE_MAX)
        {
            parseByte(port, config, (uint8_t)events[i]);
        }
        else
        {
            restartParser(port);
            port->flags.hardwareError = SERIAL_PORT_TRUE;
        }
    }

    if (count == SERIAL_PORT_READ_LIMIT)
    {
        /* A newer packet can still be waiting. The next call handles it. */
        port->flags.overrunError = SERIAL_PORT_TRUE;
    }
}

/**
 * @brief State machine of the parser: stores one byte and handles the field it belongs to (SP-04, SP-23, SP-30, SP-44).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 * @param[in]     data    Received byte
 */
static void parseByte(serialPort_t *port, const serialPortConfig_t *config, uint8_t data)
{
    const uint32_t index = port->rxCount; /* Position of the byte in rxBuffer @range 0 .. rxBufferSize - 1 */
    uint32_t       state = STATE_NONE;    /* Field to which the byte belongs */

    if (index < config->rxBufferSize)
    {
        config->rxBuffer[index] = data;
        port->rxCount           = index + 1U;
        state                   = port->rxState;
    }

    switch (state)
    {
        case STATE_HEADER:
            parseHeader(port, config);
            break;

        case STATE_LENGTH:
            port->rxCrc = serialPortConfigCalculateCrc(config->id, port->rxCrc, &config->rxBuffer[index], 1U);
            parseLength(port, config);
            break;

        case STATE_DATA:
            port->rxCrc = serialPortConfigCalculateCrc(config->id, port->rxCrc, &config->rxBuffer[index], 1U);
            parseData(port);
            break;

        case STATE_CRC:
            parseCrc(port, config);
            break;

        default:
            /* Bit error: rxCount is outside of rxBuffer, or rxState is none of the states */
            restartParser(port);
            port->flags.stateError = SERIAL_PORT_TRUE;
            break;
    }
}

/**
 * @brief Compares the last three bytes with the header (SP-24).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 */
static void parseHeader(serialPort_t *port, const serialPortConfig_t *config)
{
    uint8_t       *packet = config->rxBuffer; /* Last received bytes @range not NULL */
    const uint8_t *header = config->rxHeader; /* Expected header @range not NULL */

    if (port->rxCount >= SERIAL_PORT_HEADER_SIZE)
    {
        if ((packet[0] == header[0]) && (packet[1] == header[1]) && (packet[2] == header[2]))
        {
            port->rxState       = STATE_LENGTH;
            port->rxCount       = SERIAL_PORT_HEADER_SIZE;
            port->rxCrc         = serialPortConfigCalculateCrc(config->id, 0U, packet, SERIAL_PORT_HEADER_SIZE);
            port->callsInPacket = 0U;
        }
        else
        {
            packet[0]              = packet[1];
            packet[1]              = packet[2];
            port->rxCount          = SERIAL_PORT_HEADER_SIZE - 1U;
            port->flags.noiseError = SERIAL_PORT_TRUE;
        }
    }
}

/**
 * @brief Checks the length field when it is complete (SP-25).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 */
static void parseLength(serialPort_t *port, const serialPortConfig_t *config)
{
    uint32_t length; /* Received length field @range 0 .. 65535 */

    if (port->rxCount == DATA_OFFSET)
    {
        length = readField(&config->rxBuffer[LENGTH_OFFSET], SERIAL_PORT_LENGTH_SIZE, config->byteOrder);

        if ((length < config->rxLengthMin) || (length > config->rxLengthMax))
        {
            restartParser(port);
            port->flags.lengthError = SERIAL_PORT_TRUE;
        }
        else
        {
            port->rxLength = length;
            port->rxState  = STATE_DATA;
        }
    }
}

/**
 * @brief Waits until all data bytes are in rxBuffer (SP-23).
 * @param[in,out] port  Serial port object
 */
static void parseData(serialPort_t *port)
{
    if (port->rxCount == (DATA_OFFSET + port->rxLength))
    {
        port->rxState = STATE_CRC;
    }
}

/**
 * @brief Compares the CRC field with the calculated CRC when it is complete (SP-26, SP-27, SP-44).
 *
 * rxCount is not above rxBufferSize. So if the packet is complete, its length is
 * not above rxBufferSize - 9 either, even if rxLength has a bit error. All these
 * comparisons use ==. With >= a wrong rxCount could end a packet before its CRC
 * has arrived, and the CRC of an equal older packet in rxBuffer would accept it.
 *
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 */
static void parseCrc(serialPort_t *port, const serialPortConfig_t *config)
{
    const uint32_t length    = port->rxLength;       /* Number of data bytes @range 1 .. rxLengthMax */
    const uint32_t crcOffset = DATA_OFFSET + length; /* Position of the CRC in the packet @range 6 .. rxLengthMax + 5 */

    if (port->rxCount == (crcOffset + SERIAL_PORT_CRC_SIZE))
    {
        if (readField(&config->rxBuffer[crcOffset], SERIAL_PORT_CRC_SIZE, config->byteOrder) == port->rxCrc)
        {
            keepData(port, config, length);
        }
        else
        {
            port->flags.crcError = SERIAL_PORT_TRUE;
        }

        restartParser(port);
    }
}

/**
 * @brief Keeps the data of a valid packet for serialPortReadData() (SP-27, SP-37, SP-49).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 * @param[in]     length  Number of data bytes @range 1 .. rxLengthMax
 */
static void keepData(serialPort_t *port, const serialPortConfig_t *config, uint32_t length)
{
    if (port->flags.dataValid == SERIAL_PORT_TRUE)
    {
        /* This is not the first valid packet of this call */
        port->flags.overrunError = SERIAL_PORT_TRUE;
    }

    copyBytes(config->rxData, &config->rxBuffer[DATA_OFFSET], length);
    setUnreadLength(port, length);
    port->flags.dataValid = SERIAL_PORT_TRUE;
}

/**
 * @brief Counts the calls, reports a timeout and drops a packet that takes too long (SP-29, SP-35).
 *
 * The time of a packet is counted from its header. This way an unfinished packet
 * cannot block the parser, and a packet that arrives during a timeout is not lost.
 *
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 */
static void updateTimeout(serialPort_t *port, const serialPortConfig_t *config)
{
    const uint32_t limit = config->rxTimeoutCalls; /* Calls until a timeout, 0 if it is switched off */

    if (limit > 0U)
    {
        if (port->flags.dataValid == SERIAL_PORT_TRUE)
        {
            port->callsWithoutPacket = 0U;
        }
        else if (port->callsWithoutPacket < limit)
        {
            port->callsWithoutPacket++;
        }
        else
        {
            /* The timeout stays until the next valid packet */
        }

        if (port->callsWithoutPacket >= limit)
        {
            port->flags.timeoutError = SERIAL_PORT_TRUE;
        }

        port->callsInPacket++;

        if ((port->rxState != STATE_HEADER) && (port->callsInPacket >= limit))
        {
            restartParser(port);
        }
    }
}

/**
 * @brief Copies the unread data once (SP-39, SP-41, SP-45).
 * @param[in,out] port      Serial port object
 * @param[in]     config    Settings of the port
 * @param[out]    data      Receives the data @range not NULL
 * @param[in]     dataSize  Size of data in bytes
 * @param[out]    length    Receives the number of data bytes @range not NULL
 * @return SERIAL_PORT_OK, SERIAL_PORT_NO_DATA or the error
 */
static serialPortStatus_t takeData(serialPort_t *port, const serialPortConfig_t *config, uint8_t *data, uint32_t dataSize,
                                   uint16_t *length)
{
    const uint32_t     unreadLength = port->unreadLength; /* Number of data bytes @range 0 .. rxLengthMax */
    serialPortStatus_t status;                            /* Return value */

    if (unreadLength != ~port->unreadLengthMirror)
    {
        setUnreadLength(port, 0U);
        status = SERIAL_PORT_ERROR_STATE;
    }
    else if (unreadLength == 0U)
    {
        status = SERIAL_PORT_NO_DATA;
    }
    else if (unreadLength > dataSize)
    {
        status = SERIAL_PORT_ERROR_READ_SIZE;
    }
    else
    {
        copyBytes(data, config->rxData, unreadLength);
        setUnreadLength(port, 0U);
        *length = (uint16_t)unreadLength;
        status  = SERIAL_PORT_OK;
    }

    return status;
}
