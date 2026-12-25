/**
 * @file  serial_port.c
 * @brief Serial port packet layer: builds, sends, receives and checks packets.
 */
#include "serial_port.h"
#include "serial_port_config.h"

#include <stddef.h>

#define LENGTH_OFFSET (SERIAL_PORT_HEADER_SIZE)                 /* Position of the length field in a packet */
#define DATA_OFFSET   (LENGTH_OFFSET + SERIAL_PORT_LENGTH_SIZE) /* Position of the data in a packet */
#define ALL_BITS      (0xFFU)                                   /* XOR with this inverts a byte */

/* Field that is being received. The values differ from each other in at least 8 bits. */
#define STATE_HEADER (0x55AAU) /* Searching for the header */
#define STATE_LENGTH (0xAA55U) /* Receiving the length field */
#define STATE_DATA   (0x5AA5U) /* Receiving the data */
#define STATE_CRC    (0xA55AU) /* Receiving the CRC field */

static SerialPort_Status_t        CheckConfig(const SerialPort_Config_t *config);
static SerialPort_Status_t        CheckSizes(const SerialPort_Config_t *config);
static void                       SetConfig(SerialPort_t *port, const SerialPort_Config_t *config);
static const SerialPort_Config_t *GetConfig(const SerialPort_t *port);
static void                       RepairConfig(SerialPort_t *port, const SerialPort_Config_t *config);
static void                       SetVariable(SerialPort_Variable_t *variable, uint32_t value);
static uint32_t                   GetWrongBits(const SerialPort_Variable_t *variable);
static void                       CopyBytes(volatile uint8_t *destination, const uint8_t *source, uint32_t size);
static void                       WriteField(volatile uint8_t *field, uint32_t size, SerialPort_ByteOrder_t byteOrder,
                                             uint32_t value);
static uint32_t                   ReadField(const uint8_t *field, uint32_t size, SerialPort_ByteOrder_t byteOrder);
static SerialPort_Status_t        SendPacket(const SerialPort_Config_t *config, const uint8_t *data, uint16_t length);
static uint32_t                   BuildPacket(const SerialPort_Config_t *config, const uint8_t *data, uint16_t length);
static void                       WriteContents(const SerialPort_Config_t *config, const uint8_t *data, uint16_t length);
static void                       ClearFlags(SerialPort_Flags_t *flags);
static void                       UpdateCommError(SerialPort_Flags_t *flags);
static void                       ResetReceiver(SerialPort_t *port);
static void                       RestartParser(SerialPort_t *port);
static void                       CheckReceiver(SerialPort_t *port);
static void                       RepairReceiver(SerialPort_t *port);
static void                       ReadBytes(SerialPort_t *port, const SerialPort_Config_t *config);
static void                       ParseByte(SerialPort_t *port, const SerialPort_Config_t *config, uint8_t data);
static void                       ParseHeader(SerialPort_t *port, const SerialPort_Config_t *config, uint32_t count);
static void                       ParseLength(SerialPort_t *port, const SerialPort_Config_t *config, uint32_t count);
static void                       ParseData(SerialPort_t *port, uint32_t count);
static void                       ParseCrc(SerialPort_t *port, const SerialPort_Config_t *config, uint32_t count);
static SerialPort_Flag_t          IsCrcRight(const SerialPort_Config_t *config, uint32_t crcOffset);
static void                       KeepData(SerialPort_t *port, const SerialPort_Config_t *config, uint32_t length);
static void                       CopyToRxData(const SerialPort_Config_t *config, uint32_t length);
static void                       UpdateTimeout(SerialPort_t *port, const SerialPort_Config_t *config);
static SerialPort_Flag_t          IsDataIntact(const SerialPort_Config_t *config, const uint8_t *data, uint32_t length);
static SerialPort_Status_t        TakeData(SerialPort_t *port, const SerialPort_Config_t *config, uint8_t *data,
                                           uint32_t dataSize, uint16_t *length);

SerialPort_Status_t SerialPort_Init(SerialPort_t *port, const SerialPort_Config_t *config)
{
    SerialPort_Status_t status; /* Return value */

    /* SP-05, SP-06, SP-15 */
    if ((port == NULL) || (config == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        status = CheckConfig(config);
        SetConfig(port, (status == SERIAL_PORT_OK) ? config : NULL);
        ClearFlags(&port->flags);
        ResetReceiver(port);
        SetVariable(&port->unreadLength, 0U);
    }

    return status;
}

SerialPort_Status_t SerialPort_Send(const SerialPort_t *port, const uint8_t *data, uint16_t length)
{
    SerialPort_Status_t        status; /* Return value */
    const SerialPort_Config_t *config; /* Settings of the port, NULL if they are not valid */

    /* SP-15, SP-17 */
    if ((port == NULL) || (data == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        config = GetConfig(port);

        if (config == NULL)
        {
            status = SERIAL_PORT_ERROR_NOT_INITIALIZED;
        }
        else
        {
            status = SendPacket(config, data, length);
        }
    }

    return status;
}

SerialPort_Status_t SerialPort_Receive(SerialPort_t *port)
{
    SerialPort_Status_t        status; /* Return value */
    const SerialPort_Config_t *config; /* Settings of the port, NULL if they are not valid */

    /* SP-15, SP-20, SP-21 */
    if (port == NULL)
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        config = GetConfig(port);
        ClearFlags(&port->flags);

        if (config == NULL)
        {
            port->flags.stateError = SERIAL_PORT_TRUE;
            status                 = SERIAL_PORT_ERROR_NOT_INITIALIZED;
        }
        else
        {
            RepairConfig(port, config);
            ReadBytes(port, config);
            UpdateTimeout(port, config);
            status = SERIAL_PORT_OK;
        }

        UpdateCommError(&port->flags);
    }

    return status;
}

SerialPort_Status_t SerialPort_ReadData(SerialPort_t *port, uint8_t *data, uint32_t dataSize, uint16_t *length)
{
    SerialPort_Status_t        status; /* Return value */
    const SerialPort_Config_t *config; /* Settings of the port, NULL if they are not valid */

    /* SP-15, SP-40 */
    if ((port == NULL) || (data == NULL) || (length == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else
    {
        config = GetConfig(port);

        if (config == NULL)
        {
            status = SERIAL_PORT_ERROR_NOT_INITIALIZED;
        }
        else
        {
            status = TakeData(port, config, data, dataSize, length);
        }
    }

    return status;
}

/**
 * @brief Checks the addresses and the selections in the settings (SP-07 .. SP-10).
 * @param[in] config  Settings to check
 * @return SERIAL_PORT_OK, or the first error found
 */
static SerialPort_Status_t CheckConfig(const SerialPort_Config_t *config)
{
    SerialPort_Status_t status; /* Return value */

    if ((config->txBuffer == NULL) || (config->rxBuffer == NULL) || (config->rxData == NULL) || (config->rxDataMirror == NULL))
    {
        status = SERIAL_PORT_ERROR_NULL_POINTER;
    }
    else if (config->id >= SERIAL_PORT_ID_COUNT)
    {
        status = SERIAL_PORT_ERROR_ID;
    }
    else if ((config->txBuffer == config->rxBuffer) || (config->txBuffer == config->rxData) ||
             (config->txBuffer == config->rxDataMirror) || (config->rxBuffer == config->rxData) ||
             (config->rxBuffer == config->rxDataMirror) || (config->rxData == config->rxDataMirror))
    {
        status = SERIAL_PORT_ERROR_SHARED_BUFFER;
    }
    else if ((config->byteOrder != SERIAL_PORT_MSB_FIRST) && (config->byteOrder != SERIAL_PORT_LSB_FIRST))
    {
        status = SERIAL_PORT_ERROR_BYTE_ORDER;
    }
    else
    {
        status = CheckSizes(config);
    }

    return status;
}

/**
 * @brief Checks the sizes in the settings (SP-11 .. SP-14, SP-36).
 * @param[in] config  Settings to check
 * @return SERIAL_PORT_OK, or the first error found
 */
static SerialPort_Status_t CheckSizes(const SerialPort_Config_t *config)
{
    const uint32_t      longestData   = config->rxLengthMax;                     /* Longest data to receive @range 0 .. 65535 */
    const uint32_t      longestPacket = longestData + SERIAL_PORT_OVERHEAD_SIZE; /* Longest packet @range 9 .. 65544 */
    SerialPort_Status_t status;                                                  /* Return value */

    if (config->txBufferSize <= SERIAL_PORT_OVERHEAD_SIZE)
    {
        status = SERIAL_PORT_ERROR_TX_BUFFER_SIZE;
    }
    else if ((config->rxLengthMin == 0U) || (config->rxLengthMin > config->rxLengthMax))
    {
        status = SERIAL_PORT_ERROR_RX_LENGTH_RANGE;
    }
    else if (config->rxBufferSize < longestPacket)
    {
        status = SERIAL_PORT_ERROR_RX_BUFFER_SIZE;
    }
    else if (config->rxDataSize < longestData)
    {
        status = SERIAL_PORT_ERROR_RX_DATA_SIZE;
    }
    else if (config->rxReadLimit < (2U * longestPacket))
    {
        status = SERIAL_PORT_ERROR_RX_READ_LIMIT;
    }
    else
    {
        status = SERIAL_PORT_OK;
    }

    return status;
}

/**
 * @brief Writes the address of the settings to all copies (SP-05, SP-43).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port, NULL if they are not valid
 */
static void SetConfig(SerialPort_t *port, const SerialPort_Config_t *config)
{
    port->config        = config;
    port->configMirror1 = config;
    port->configMirror2 = config;
}

/**
 * @brief Returns the address of the settings that is stored in at least two of the three copies (SP-15, SP-43).
 * @param[in] port  Serial port object
 * @return Settings of the port, NULL if SerialPort_Init() has not succeeded or if all copies are different
 */
static const SerialPort_Config_t *GetConfig(const SerialPort_t *port)
{
    const SerialPort_Config_t *config  = port->config;        /* Return value */
    const SerialPort_Config_t *mirror1 = port->configMirror1; /* Second copy */
    const SerialPort_Config_t *mirror2 = port->configMirror2; /* Third copy */

    if ((config != mirror1) && (config != mirror2))
    {
        config = (mirror1 == mirror2) ? mirror1 : NULL;
    }

    return config;
}

/**
 * @brief Repairs a copy of the address with a bit error and reports it (SP-43).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port from GetConfig() @range not NULL
 */
static void RepairConfig(SerialPort_t *port, const SerialPort_Config_t *config)
{
    const SerialPort_Config_t *copy    = port->config;        /* First copy */
    const SerialPort_Config_t *mirror1 = port->configMirror1; /* Second copy */
    const SerialPort_Config_t *mirror2 = port->configMirror2; /* Third copy */

    if ((copy != config) || (mirror1 != config) || (mirror2 != config))
    {
        SetConfig(port, config);
        port->flags.stateError = SERIAL_PORT_TRUE;
    }
}

/**
 * @brief Writes a variable and its mirror (SP-44, SP-45).
 * @param[out] variable  Variable of the object @range not NULL
 * @param[in]  value     New value
 */
static void SetVariable(SerialPort_Variable_t *variable, uint32_t value)
{
    variable->value  = value;
    variable->mirror = ~value;
}

/**
 * @brief Compares a variable with its mirror (SP-44).
 * @param[in] variable  Variable of the object @range not NULL
 * @return Bits that differ, 0 if there are none
 */
static uint32_t GetWrongBits(const SerialPort_Variable_t *variable)
{
    const uint32_t value  = variable->value;  /* Value of the variable */
    const uint32_t mirror = variable->mirror; /* The same value with all bits inverted */

    return value ^ ~mirror;
}

/**
 * @brief Copies bytes (SP-16, SP-39).
 * @param[out] destination  Address to copy to. volatile, so that the bytes are really written @range not NULL
 * @param[in]  source       Address to copy from @range not NULL
 * @param[in]  size         Number of bytes
 */
static void CopyBytes(volatile uint8_t *destination, const uint8_t *source, uint32_t size)
{
    uint32_t i; /* Index of the byte */

    for (i = 0U; i < size; i++)
    {
        destination[i] = source[i];
    }
}

/**
 * @brief Writes a number into a packet field (SP-03).
 * @param[out] field      First byte of the field. volatile, so that the bytes are really written @range not NULL
 * @param[in]  size       Size of the field in bytes @range 1 .. 4
 * @param[in]  byteOrder  Byte order of the field
 * @param[in]  value      Number to write
 */
static void WriteField(volatile uint8_t *field, uint32_t size, SerialPort_ByteOrder_t byteOrder, uint32_t value)
{
    uint32_t remaining = value; /* Part of the number that is not written yet */
    uint32_t i;                 /* Number of bytes written @range 0 .. 4 */

    for (i = 0U; i < size; i++)
    {
        if (byteOrder == SERIAL_PORT_LSB_FIRST)
        {
            field[i] = (uint8_t)(remaining & 0xFFU);
        }
        else
        {
            field[(size - 1U) - i] = (uint8_t)(remaining & 0xFFU);
        }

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
static uint32_t ReadField(const uint8_t *field, uint32_t size, SerialPort_ByteOrder_t byteOrder)
{
    uint32_t value = 0U; /* Return value */
    uint32_t i;          /* Number of bytes read @range 0 .. 4 */

    for (i = 0U; i < size; i++)
    {
        if (byteOrder == SERIAL_PORT_LSB_FIRST)
        {
            value = (value << 8U) | (uint32_t)field[(size - 1U) - i];
        }
        else
        {
            value = (value << 8U) | (uint32_t)field[i];
        }
    }

    return value;
}

/**
 * @brief Builds a packet and passes it to the hardware (SP-16, SP-18, SP-19).
 * @param[in] config  Settings of the port
 * @param[in] data    Data of the packet @range not NULL
 * @param[in] length  Number of data bytes
 * @return SERIAL_PORT_OK if the packet was passed to the hardware, otherwise the error
 */
static SerialPort_Status_t SendPacket(const SerialPort_Config_t *config, const uint8_t *data, uint16_t length)
{
    SerialPort_Status_t status;     /* Return value */
    uint32_t            packetSize; /* Size of the packet in bytes @range 10 .. 65544 */

    if ((length == 0U) || (((uint32_t)length + SERIAL_PORT_OVERHEAD_SIZE) > config->txBufferSize))
    {
        status = SERIAL_PORT_ERROR_TX_LENGTH;
    }
    else
    {
        packetSize = BuildPacket(config, data, length);

        if (SerialPortConfig_Send(config->id, config->txBuffer, packetSize) == SERIAL_PORT_TRUE)
        {
            status = SERIAL_PORT_OK;
        }
        else
        {
            status = SERIAL_PORT_ERROR_TX_HARDWARE;
        }
    }

    return status;
}

/**
 * @brief Builds a packet in txBuffer (SP-01 .. SP-04, SP-46).
 *
 * If a bit in txBuffer changes before or during the calculation of the CRC, the
 * CRC fits to the wrong packet. Therefore the packet is written again afterwards.
 * Then the CRC does not fit any more, and the receiver drops the packet.
 *
 * @param[in] config  Settings of the port
 * @param[in] data    Data of the packet @range not NULL
 * @param[in] length  Number of data bytes @range 1 .. txBufferSize - SERIAL_PORT_OVERHEAD_SIZE
 * @return Size of the packet in bytes
 */
static uint32_t BuildPacket(const SerialPort_Config_t *config, const uint8_t *data, uint16_t length)
{
    const uint32_t crcOffset = DATA_OFFSET + (uint32_t)length; /* Position of the CRC in the packet @range 6 .. 65540 */
    uint32_t       crc;                                        /* CRC of the packet */

    WriteContents(config, data, length);
    crc = SerialPortConfig_CalculateCrc(config->id, config->txBuffer, crcOffset);
    WriteContents(config, data, length);
    WriteField(&config->txBuffer[crcOffset], SERIAL_PORT_CRC_SIZE, config->byteOrder, crc);

    return crcOffset + SERIAL_PORT_CRC_SIZE;
}

/**
 * @brief Writes everything in front of the CRC to txBuffer: header, length and data (SP-01 .. SP-03, SP-16).
 * @param[in] config  Settings of the port
 * @param[in] data    Data of the packet @range not NULL
 * @param[in] length  Number of data bytes @range 1 .. txBufferSize - SERIAL_PORT_OVERHEAD_SIZE
 */
static void WriteContents(const SerialPort_Config_t *config, const uint8_t *data, uint16_t length)
{
    uint8_t *packet = config->txBuffer; /* First byte of the packet @range not NULL */

    CopyBytes(packet, config->txHeader, SERIAL_PORT_HEADER_SIZE);
    WriteField(&packet[LENGTH_OFFSET], SERIAL_PORT_LENGTH_SIZE, config->byteOrder, length);
    CopyBytes(&packet[DATA_OFFSET], data, length);
}

/**
 * @brief Sets all flags to SERIAL_PORT_FALSE (SP-05, SP-21, SP-42).
 * @param[out] flags  Flags to clear
 */
static void ClearFlags(SerialPort_Flags_t *flags)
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
 * @param[in,out] flags  Flags of this call
 */
static void UpdateCommError(SerialPort_Flags_t *flags)
{
    /* Errors on the line */
    if ((flags->noiseError != SERIAL_PORT_FALSE) || (flags->lengthError != SERIAL_PORT_FALSE) ||
        (flags->crcError != SERIAL_PORT_FALSE) || (flags->timeoutError != SERIAL_PORT_FALSE))
    {
        flags->commError = SERIAL_PORT_TRUE;
    }

    /* Errors on this side */
    if ((flags->overrunError != SERIAL_PORT_FALSE) || (flags->hardwareError != SERIAL_PORT_FALSE) ||
        (flags->stateError != SERIAL_PORT_FALSE))
    {
        flags->commError = SERIAL_PORT_TRUE;
    }
}

/**
 * @brief Sets the receiver to the state after SerialPort_Init() (SP-05, SP-44).
 * @param[in,out] port  Serial port object
 */
static void ResetReceiver(SerialPort_t *port)
{
    RestartParser(port);
    SetVariable(&port->length, 0U);
    SetVariable(&port->callsWithoutPacket, 0U);
}

/**
 * @brief Drops the packet being received and starts to search for the next header (SP-23).
 * @param[in,out] port  Serial port object
 */
static void RestartParser(SerialPort_t *port)
{
    SetVariable(&port->state, STATE_HEADER);
    SetVariable(&port->count, 0U);
    SetVariable(&port->callsInPacket, 0U);
}

/**
 * @brief Compares the variables of the receiver with their mirrors. To be called before they are used (SP-44).
 * @param[in,out] port  Serial port object
 */
static void CheckReceiver(SerialPort_t *port)
{
    uint32_t wrongBits; /* Bits that differ, 0 if there are none */

    wrongBits  = GetWrongBits(&port->state);
    wrongBits |= GetWrongBits(&port->count);
    wrongBits |= GetWrongBits(&port->length);
    wrongBits |= GetWrongBits(&port->callsWithoutPacket);
    wrongBits |= GetWrongBits(&port->callsInPacket);

    if (wrongBits != 0U)
    {
        RepairReceiver(port);
    }
}

/**
 * @brief Restarts the receiver after a bit error and reports it. The packet being received is dropped (SP-30, SP-44).
 * @param[in,out] port  Serial port object
 */
static void RepairReceiver(SerialPort_t *port)
{
    ResetReceiver(port);
    port->flags.stateError = SERIAL_PORT_TRUE;
}

/**
 * @brief Reads bytes until no byte is waiting or rxReadLimit is reached (SP-22, SP-28, SP-38).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 */
static void ReadBytes(SerialPort_t *port, const SerialPort_Config_t *config)
{
    SerialPort_RxResult_t result    = SERIAL_PORT_RX_BYTE; /* Result of the last read attempt */
    uint32_t              readCount = 0U;                  /* Number of read attempts @range 0 .. rxReadLimit */
    uint8_t               data      = 0U;                  /* Received byte */

    while ((result != SERIAL_PORT_RX_EMPTY) && (readCount < config->rxReadLimit))
    {
        result = SerialPortConfig_Receive(config->id, &data);
        readCount++;

        if (result != SERIAL_PORT_RX_EMPTY)
        {
            CheckReceiver(port);

            if (result == SERIAL_PORT_RX_BYTE)
            {
                ParseByte(port, config, data);
            }
            else
            {
                RestartParser(port);
                port->flags.hardwareError = SERIAL_PORT_TRUE;
            }
        }
    }

    if (result != SERIAL_PORT_RX_EMPTY)
    {
        /* A newer packet can still be waiting */
        port->flags.overrunError = SERIAL_PORT_TRUE;
    }
}

/**
 * @brief State machine of the parser: stores one byte and checks the field it belongs to (SP-23, SP-30).
 * @param[in,out] port    Serial port object, checked with CheckReceiver()
 * @param[in]     config  Settings of the port
 * @param[in]     data    Received byte
 */
static void ParseByte(SerialPort_t *port, const SerialPort_Config_t *config, uint8_t data)
{
    const uint32_t state = port->state.value; /* Field being received */
    const uint32_t index = port->count.value; /* Position of the byte in rxBuffer @range 0 .. rxBufferSize - 1 */
    const uint32_t count = index + 1U;        /* Number of bytes in rxBuffer @range 1 .. rxBufferSize */

    if (index >= config->rxBufferSize)
    {
        /* Only possible after a bit error in this moment. The memory behind rxBuffer must not be changed. */
        RepairReceiver(port);
    }
    else
    {
        config->rxBuffer[index] = data;
        SetVariable(&port->count, count);

        switch (state)
        {
            case STATE_HEADER:
                ParseHeader(port, config, count);
                break;

            case STATE_LENGTH:
                ParseLength(port, config, count);
                break;

            case STATE_DATA:
                ParseData(port, count);
                break;

            case STATE_CRC:
                ParseCrc(port, config, count);
                break;

            default:
                /* Only possible after a bit error in this moment */
                RepairReceiver(port);
                break;
        }
    }
}

/**
 * @brief Compares the last three bytes with rxHeader (SP-24).
 *
 * If they differ, only the oldest byte is dropped, because the header can start
 * with one of the other two. This way every header is found, also directly
 * after noise and with repeated bytes such as AA AA 55.
 *
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 * @param[in]     count   Number of bytes in rxBuffer @range 1 .. 3
 */
static void ParseHeader(SerialPort_t *port, const SerialPort_Config_t *config, uint32_t count)
{
    uint8_t       *packet = config->rxBuffer; /* Last received bytes @range not NULL */
    const uint8_t *header = config->rxHeader; /* Expected header @range not NULL */

    if (count == SERIAL_PORT_HEADER_SIZE)
    {
        if ((packet[0] == header[0]) && (packet[1] == header[1]) && (packet[2] == header[2]))
        {
            SetVariable(&port->state, STATE_LENGTH);
        }
        else
        {
            packet[0] = packet[1];
            packet[1] = packet[2];
            SetVariable(&port->count, SERIAL_PORT_HEADER_SIZE - 1U);
            port->flags.noiseError = SERIAL_PORT_TRUE;
        }
    }
}

/**
 * @brief Checks the length field when it is complete (SP-25).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 * @param[in]     count   Number of bytes in rxBuffer @range 4 .. 5
 */
static void ParseLength(SerialPort_t *port, const SerialPort_Config_t *config, uint32_t count)
{
    uint32_t length; /* Received length field @range 0 .. 65535 */

    if (count == DATA_OFFSET)
    {
        length = ReadField(&config->rxBuffer[LENGTH_OFFSET], SERIAL_PORT_LENGTH_SIZE, config->byteOrder);

        if ((length < config->rxLengthMin) || (length > config->rxLengthMax))
        {
            RestartParser(port);
            port->flags.lengthError = SERIAL_PORT_TRUE;
        }
        else
        {
            SetVariable(&port->length, length);
            SetVariable(&port->state, STATE_DATA);
        }
    }
}

/**
 * @brief Waits until all data bytes are in rxBuffer (SP-23).
 * @param[in,out] port   Serial port object
 * @param[in]     count  Number of bytes in rxBuffer @range 6 .. rxLengthMax + 5
 */
static void ParseData(SerialPort_t *port, uint32_t count)
{
    const uint32_t length = port->length.value; /* Number of data bytes @range 1 .. rxLengthMax */

    if (count == (DATA_OFFSET + length))
    {
        SetVariable(&port->state, STATE_CRC);
    }
}

/**
 * @brief Checks the CRC when it is complete (SP-26, SP-27).
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 * @param[in]     count   Number of bytes in rxBuffer @range 7 .. rxLengthMax + 9
 */
static void ParseCrc(SerialPort_t *port, const SerialPort_Config_t *config, uint32_t count)
{
    const uint32_t length    = port->length.value;   /* Number of data bytes @range 1 .. rxLengthMax */
    const uint32_t crcOffset = DATA_OFFSET + length; /* Position of the CRC in the packet @range 6 .. rxLengthMax + 5 */

    if (count == (crcOffset + SERIAL_PORT_CRC_SIZE))
    {
        if (IsCrcRight(config, crcOffset) == SERIAL_PORT_TRUE)
        {
            KeepData(port, config, length);
        }
        else
        {
            port->flags.crcError = SERIAL_PORT_TRUE;
        }

        RestartParser(port);
    }
}

/**
 * @brief Compares the CRC field in rxBuffer with the CRC of the bytes in front of it (SP-26).
 * @param[in] config     Settings of the port
 * @param[in] crcOffset  Position of the CRC in the packet @range 6 .. rxLengthMax + 5
 * @return SERIAL_PORT_TRUE if they are equal, otherwise SERIAL_PORT_FALSE
 */
static SerialPort_Flag_t IsCrcRight(const SerialPort_Config_t *config, uint32_t crcOffset)
{
    const uint32_t receivedCrc   = ReadField(&config->rxBuffer[crcOffset], SERIAL_PORT_CRC_SIZE, config->byteOrder);
    const uint32_t calculatedCrc = SerialPortConfig_CalculateCrc(config->id, config->rxBuffer, crcOffset);

    return (receivedCrc == calculatedCrc) ? SERIAL_PORT_TRUE : SERIAL_PORT_FALSE;
}

/**
 * @brief Keeps the data of a valid packet for SerialPort_ReadData() (SP-27, SP-37, SP-47).
 *
 * If a bit in rxBuffer changes after the CRC check, rxData and its mirror both get
 * the wrong bit. Therefore the CRC is checked again after the data was copied.
 *
 * @param[in,out] port    Serial port object
 * @param[in]     config  Settings of the port
 * @param[in]     length  Number of data bytes @range 1 .. rxLengthMax
 */
static void KeepData(SerialPort_t *port, const SerialPort_Config_t *config, uint32_t length)
{
    if (port->flags.dataValid != SERIAL_PORT_FALSE)
    {
        /* This is not the first valid packet of this call */
        port->flags.overrunError = SERIAL_PORT_TRUE;
    }

    CopyToRxData(config, length);

    if (IsCrcRight(config, DATA_OFFSET + length) == SERIAL_PORT_TRUE)
    {
        SetVariable(&port->unreadLength, length);
        port->flags.dataValid = SERIAL_PORT_TRUE;
    }
    else
    {
        SetVariable(&port->unreadLength, 0U);
        port->flags.dataValid  = SERIAL_PORT_FALSE;
        port->flags.stateError = SERIAL_PORT_TRUE;
    }
}

/**
 * @brief Copies the data of the packet in rxBuffer to rxData and its mirror (SP-27, SP-45).
 * @param[in] config  Settings of the port
 * @param[in] length  Number of data bytes @range 1 .. rxLengthMax
 */
static void CopyToRxData(const SerialPort_Config_t *config, uint32_t length)
{
    const uint8_t *data = &config->rxBuffer[DATA_OFFSET]; /* First data byte of the packet @range not NULL */
    uint32_t       i;                                     /* Index of the byte @range 0 .. rxLengthMax */

    for (i = 0U; i < length; i++)
    {
        config->rxData[i]       = data[i];
        config->rxDataMirror[i] = data[i] ^ ALL_BITS;
    }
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
static void UpdateTimeout(SerialPort_t *port, const SerialPort_Config_t *config)
{
    const uint32_t limit = config->rxTimeoutCalls; /* Calls until a timeout, 0 if it is switched off */
    uint32_t       state;                          /* Field being received */
    uint32_t       callsWithoutPacket;             /* Calls since the last valid packet @range 0 .. limit */
    uint32_t       callsInPacket;                  /* Calls since the header of the packet being received @range 1 .. limit */

    CheckReceiver(port);

    if (limit > 0U)
    {
        state              = port->state.value;
        callsWithoutPacket = port->callsWithoutPacket.value;
        callsInPacket      = port->callsInPacket.value + 1U;

        if (port->flags.dataValid == SERIAL_PORT_TRUE)
        {
            callsWithoutPacket = 0U;
        }
        else if (callsWithoutPacket < limit)
        {
            callsWithoutPacket++;
        }
        else
        {
            /* The timeout stays until the next valid packet */
        }

        SetVariable(&port->callsWithoutPacket, callsWithoutPacket);

        if (callsWithoutPacket >= limit)
        {
            port->flags.timeoutError = SERIAL_PORT_TRUE;
        }

        if (state != STATE_HEADER)
        {
            if (callsInPacket >= limit)
            {
                RestartParser(port);
            }
            else
            {
                SetVariable(&port->callsInPacket, callsInPacket);
            }
        }
    }
}

/**
 * @brief Compares data with the mirror of rxData (SP-45).
 * @param[in] config  Settings of the port
 * @param[in] data    Data to check @range not NULL
 * @param[in] length  Number of data bytes @range 1 .. rxLengthMax
 * @return SERIAL_PORT_TRUE if they are equal, otherwise SERIAL_PORT_FALSE
 */
static SerialPort_Flag_t IsDataIntact(const SerialPort_Config_t *config, const uint8_t *data, uint32_t length)
{
    uint32_t errors = 0U; /* Bits that differ, 0 if there are none */
    uint32_t i;           /* Index of the byte @range 0 .. rxLengthMax */

    for (i = 0U; i < length; i++)
    {
        errors |= (uint32_t)data[i] ^ (uint32_t)config->rxDataMirror[i] ^ ALL_BITS;
    }

    return (errors == 0U) ? SERIAL_PORT_TRUE : SERIAL_PORT_FALSE;
}

/**
 * @brief Copies the unread data and compares the copy with the mirror (SP-39, SP-41, SP-45).
 * @param[in,out] port      Serial port object
 * @param[in]     config    Settings of the port
 * @param[out]    data      Receives the data @range not NULL
 * @param[in]     dataSize  Size of data in bytes
 * @param[out]    length    Receives the number of data bytes @range not NULL
 * @return SERIAL_PORT_OK, SERIAL_PORT_NO_DATA or the error
 */
static SerialPort_Status_t TakeData(SerialPort_t *port, const SerialPort_Config_t *config, uint8_t *data,
                                    uint32_t dataSize, uint16_t *length)
{
    const uint32_t      unreadLength = port->unreadLength.value; /* Number of data bytes @range 0 .. rxLengthMax */
    SerialPort_Status_t status;                                  /* Return value */

    if (GetWrongBits(&port->unreadLength) != 0U)
    {
        SetVariable(&port->unreadLength, 0U);
        status = SERIAL_PORT_ERROR_DATA_CORRUPTED;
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
        SetVariable(&port->unreadLength, 0U);
        CopyBytes(data, config->rxData, unreadLength);

        if (IsDataIntact(config, data, unreadLength) == SERIAL_PORT_TRUE)
        {
            *length = (uint16_t)unreadLength;
            status  = SERIAL_PORT_OK;
        }
        else
        {
            status = SERIAL_PORT_ERROR_DATA_CORRUPTED;
        }
    }

    return status;
}
