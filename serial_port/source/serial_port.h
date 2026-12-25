/**
 * @file  serial_port.h
 * @brief Serial port packet layer: builds, sends, receives and checks packets.
 *
 * This file and serial_port.c are the same in every application. Everything
 * that depends on the application is in serial_port_config.h/.c.
 *
 *   | header  | length  | data           | CRC     |
 *   | 3 bytes | 2 bytes | "length" bytes | 4 bytes |
 *
 * The length field is the number of data bytes. The CRC is calculated over the
 * header, the length and the data.
 *
 * Every serial port is one serialPort_t object. Objects share no data, so each
 * of them can be used in a different task. SP-xx in the comments is the number
 * of the requirement in docs/design_description.md, which also describes the
 * protection against single bit errors in the memory (SEU) and its limits.
 */
#ifndef SERIAL_PORT_H
#define SERIAL_PORT_H

#include <stdint.h>

#define SERIAL_PORT_HEADER_SIZE (3U) /**< Size of the header in bytes */
#define SERIAL_PORT_LENGTH_SIZE (2U) /**< Size of the length field in bytes */
#define SERIAL_PORT_CRC_SIZE    (4U) /**< Size of the CRC field in bytes */

/** Size of a packet without its data in bytes. Packet buffers need this in addition to the data. */
#define SERIAL_PORT_OVERHEAD_SIZE (SERIAL_PORT_HEADER_SIZE + SERIAL_PORT_LENGTH_SIZE + SERIAL_PORT_CRC_SIZE)

/** Number of a serial port. The values are defined in serial_port_config.h. */
typedef uint8_t serialPortId_t;

/**
 * Flag with the value SERIAL_PORT_TRUE or SERIAL_PORT_FALSE. Both values are different from 0, so always compare:
 * dataValid == SERIAL_PORT_TRUE, and the errors != SERIAL_PORT_FALSE.
 */
typedef uint16_t serialPortFlag_t;

#define SERIAL_PORT_TRUE  (0xAA55U) /**< The flag is set. All 16 bits differ from SERIAL_PORT_FALSE */
#define SERIAL_PORT_FALSE (0x55AAU) /**< The flag is not set */

/** Return value of the interface functions. SERIAL_PORT_OK differs from all others in at least 6 bits. */
typedef enum
{
    SERIAL_PORT_OK = 0x5AA5,            /**< No error */
    SERIAL_PORT_NO_DATA = 1,            /**< No packet since the last serialPortReadData() */
    SERIAL_PORT_ERROR_NULL_POINTER,     /**< A pointer argument or a buffer address is NULL */
    SERIAL_PORT_ERROR_NOT_INITIALIZED,  /**< serialPortInit() has not succeeded, or the address of the settings has a bit error */
    SERIAL_PORT_ERROR_ID,               /**< Configuration: id is not below SERIAL_PORT_ID_COUNT */
    SERIAL_PORT_ERROR_BYTE_ORDER,       /**< Configuration: byteOrder is not a defined value */
    SERIAL_PORT_ERROR_TX_BUFFER_SIZE,   /**< Configuration: txBufferSize is outside of its range */
    SERIAL_PORT_ERROR_RX_LENGTH_RANGE,  /**< Configuration: rxLengthMin is 0 or above rxLengthMax */
    SERIAL_PORT_ERROR_RX_BUFFER_SIZE,   /**< Configuration: rxBufferSize is outside of its range */
    SERIAL_PORT_ERROR_RX_DATA_SIZE,     /**< Configuration: rxData cannot hold all data that fits into rxBuffer */
    SERIAL_PORT_ERROR_BUFFER_OVERLAP,   /**< Configuration: buffers or the object share memory, or an address wraps around */
    SERIAL_PORT_ERROR_TX_LENGTH,        /**< Data to send is empty or does not fit into txBuffer */
    SERIAL_PORT_ERROR_TX_HARDWARE,      /**< serialPortConfigSend() reported an error */
    SERIAL_PORT_ERROR_READ_SIZE,        /**< The received data is longer than the memory for it. It can still be read */
    SERIAL_PORT_ERROR_STATE             /**< Bit error in the length of the unread data. The data is dropped */
} serialPortStatus_t;

/** Byte order of the length and CRC fields */
typedef enum
{
    SERIAL_PORT_MSB_FIRST = 0,          /**< Most significant byte is sent first (big endian) */
    SERIAL_PORT_LSB_FIRST               /**< Least significant byte is sent first (little endian) */
} serialPortByteOrder_t;

/** Settings of one serial port, given to serialPortInit() */
typedef struct
{
    /** Port number, passed to the functions in serial_port_config.c @range 0 .. SERIAL_PORT_ID_COUNT - 1 */
    serialPortId_t id;

    /** Byte order of the length and CRC fields */
    serialPortByteOrder_t byteOrder;

    /** Header of the packets to send */
    uint8_t txHeader[SERIAL_PORT_HEADER_SIZE];

    /** Memory in which the packet to send is built @range not NULL */
    uint8_t *txBuffer;

    /** Size of txBuffer in bytes: longest data to send + 9 @range 10 .. SERIAL_PORT_DATA_SIZE_MAX + 9 */
    uint32_t txBufferSize;

    /** Header of the packets to receive */
    uint8_t rxHeader[SERIAL_PORT_HEADER_SIZE];

    /** Smallest valid length field @range 1 .. rxLengthMax */
    uint16_t rxLengthMin;

    /** Largest valid length field. Equal to rxLengthMin if the size is fixed @range rxLengthMin .. SERIAL_PORT_DATA_SIZE_MAX */
    uint16_t rxLengthMax;

    /** Memory in which the received packet is collected @range not NULL */
    uint8_t *rxBuffer;

    /** Size of rxBuffer in bytes: longest data to receive + 9 @range rxLengthMax + 9 .. SERIAL_PORT_DATA_SIZE_MAX + 9 */
    uint32_t rxBufferSize;

    /** Memory for the data of the last valid packet, to be read with serialPortReadData() @range not NULL */
    uint8_t *rxData;

    /** Size of rxData in bytes @range rxBufferSize - 9 .. 4294967295 */
    uint32_t rxDataSize;

    /** serialPortReceive() calls without a valid packet until timeoutError is set. One packet must not take
     *  longer than this either, otherwise it is dropped. 0 switches both off */
    uint32_t rxTimeoutCalls;
} serialPortConfig_t;

/** Result of the last serialPortReceive() call as separate flags */
typedef struct
{
    serialPortFlag_t dataValid;         /**< A valid packet was received. serialPortReadData() returns the last one */
    serialPortFlag_t commError;         /**< At least one of the errors below is present */
    serialPortFlag_t noiseError;        /**< Bytes that do not belong to a packet were received */
    serialPortFlag_t lengthError;       /**< The length field is not within rxLengthMin .. rxLengthMax */
    serialPortFlag_t crcError;          /**< The received CRC differs from the calculated CRC */
    serialPortFlag_t timeoutError;      /**< No valid packet for rxTimeoutCalls calls. Stays set until the next valid packet */
    serialPortFlag_t overrunError;      /**< Several valid packets, the last one was kept. Or SERIAL_PORT_READ_LIMIT was reached */
    serialPortFlag_t hardwareError;     /**< serialPortConfigReceive() reported an error */
    serialPortFlag_t stateError;        /**< A bit error in the memory of the port was found, or it is not initialized */
} serialPortFlags_t;

/** One serial port. Everything is internal, the flags are read with serialPortGetFlags(). */
typedef struct
{
    serialPortFlag_t          isInitialized; /**< Internal: SERIAL_PORT_TRUE after serialPortInit() succeeded */
    const serialPortConfig_t *config;        /**< Internal: settings of the port */

    /** Internal: second copy of config, compared once per call. volatile, so that the compiler really reads it */
    const serialPortConfig_t *volatile configMirror;

    serialPortFlags_t          flags;        /**< Internal: result of the last serialPortReceive() call */
    volatile serialPortFlags_t flagsMirror;  /**< Internal: flags with all bits inverted */

    uint32_t          unreadLength;          /**< Internal: unread bytes in rxData, 0 if there are none @range 0 .. rxLengthMax */
    volatile uint32_t unreadLengthMirror;    /**< Internal: unreadLength with all bits inverted */

    uint32_t rxState;                        /**< Internal: field being received, one of the STATE_ values in serial_port.c */
    uint32_t rxCount;                        /**< Internal: number of bytes in rxBuffer @range 0 .. rxBufferSize - 1 */
    uint32_t rxLength;                       /**< Internal: length field of the packet being received @range 0 .. rxLengthMax */
    uint32_t rxCrc;                          /**< Internal: CRC of the packet being received */
    uint32_t callsWithoutPacket;             /**< Internal: calls since the last valid packet @range 0 .. rxTimeoutCalls */
    uint32_t callsInPacket;                  /**< Internal: calls since the last header, only used inside a packet */
} serialPort_t;

/**
 * @brief Checks the settings and prepares a serial port object.
 *
 * To be called once for each port before it is used. Only this function checks
 * the settings. It also compares the memory of this port with the buffers of
 * all other ports in serialPortConfigTable.
 *
 * The object only keeps the address of the settings. They have to be const,
 * like serialPortConfigTable. The UART itself (baud rate, pins) is set up by
 * the application.
 *
 * @param[out] port    Object to prepare
 * @param[in]  config  Settings of the port, must stay valid as long as the object is used
 * @return SERIAL_PORT_OK, or the first error found. The object cannot be used after an error.
 */
serialPortStatus_t serialPortInit(serialPort_t *port, const serialPortConfig_t *config);

/**
 * @brief Builds a packet around the data and sends it.
 * @param[in] port    Initialized object
 * @param[in] data    Data to send @range not NULL
 * @param[in] length  Number of data bytes @range 1 .. txBufferSize - 9
 * @return SERIAL_PORT_OK if the packet was passed to the hardware, otherwise the error
 */
serialPortStatus_t serialPortSend(const serialPort_t *port, const uint8_t *data, uint16_t length);

/**
 * @brief Handles the received bytes and renews the flags. To be called periodically.
 *
 * If several valid packets have arrived since the last call, the last one is
 * kept and overrunError is set. One call handles at most SERIAL_PORT_READ_LIMIT
 * bytes, the others are handled by the next call.
 *
 * @param[in,out] port  Initialized object
 * @return SERIAL_PORT_OK, also if there are errors: these are only in the flags. SERIAL_PORT_ERROR_NULL_POINTER, or
 *         SERIAL_PORT_ERROR_NOT_INITIALIZED together with stateError, if nothing could be received
 */
serialPortStatus_t serialPortReceive(serialPort_t *port);

/**
 * @brief Copies the flags of the last serialPortReceive() call.
 *
 * If a flag differs from its mirror, dataValid is SERIAL_PORT_FALSE, and
 * commError and stateError are SERIAL_PORT_TRUE. This is also the result if
 * serialPortInit() was never called.
 *
 * @param[in]  port   Object
 * @param[out] flags  Receives the flags @range not NULL
 * @return SERIAL_PORT_OK or SERIAL_PORT_ERROR_NULL_POINTER
 */
serialPortStatus_t serialPortGetFlags(const serialPort_t *port, serialPortFlags_t *flags);

/**
 * @brief Reads the data of the last valid packet. Every packet can be read once.
 *
 * To be called after serialPortReceive(), in the same task. Data that has not
 * been read is replaced when the next valid packet arrives.
 *
 * @param[in,out] port      Initialized object
 * @param[out]    data      Receives the data, not changed if the result is not SERIAL_PORT_OK @range not NULL
 * @param[in]     dataSize  Size of data in bytes
 * @param[out]    length    Receives the number of data bytes, not changed if the result is not SERIAL_PORT_OK @range not NULL
 * @return SERIAL_PORT_OK if there was new data, SERIAL_PORT_NO_DATA if there was none, otherwise the error
 */
serialPortStatus_t serialPortReadData(serialPort_t *port, uint8_t *data, uint32_t dataSize, uint16_t *length);

#endif /* SERIAL_PORT_H */
