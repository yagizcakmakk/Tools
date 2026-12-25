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
 * Every serial port is one SerialPort_t object. Objects share no data, so each
 * of them can be used in a different task. SP-xx in the comments is the number
 * of the requirement in README.md.
 *
 * Single bit errors in the memory (SEU): flags have values that differ in all
 * bits, and everything that is kept between two calls has a mirror, a copy that
 * is compared before the use. An error is reported, and the port keeps working.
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
typedef uint8_t SerialPort_Id_t;

/**
 * Flag with the value SERIAL_PORT_TRUE or SERIAL_PORT_FALSE. Both values are different from 0, so always compare:
 * dataValid == SERIAL_PORT_TRUE, and the errors != SERIAL_PORT_FALSE. This way a flag with a bit error never
 * means that everything is all right.
 */
typedef uint16_t SerialPort_Flag_t;

#define SERIAL_PORT_TRUE  (0xAA55U) /**< The flag is set. All 16 bits differ from SERIAL_PORT_FALSE */
#define SERIAL_PORT_FALSE (0x55AAU) /**< The flag is not set */

/** Return value of the interface functions. SERIAL_PORT_OK differs from all others in at least 6 bits. */
typedef enum
{
    SERIAL_PORT_OK = 0x5AA5,            /**< No error */
    SERIAL_PORT_NO_DATA = 1,            /**< No packet since the last SerialPort_ReadData() */
    SERIAL_PORT_ERROR_NULL_POINTER,     /**< A pointer argument or a buffer address is NULL */
    SERIAL_PORT_ERROR_NOT_INITIALIZED,  /**< SerialPort_Init() has not succeeded for this object, or its memory was overwritten */
    SERIAL_PORT_ERROR_ID,               /**< Configuration: id is not below SERIAL_PORT_ID_COUNT */
    SERIAL_PORT_ERROR_SHARED_BUFFER,    /**< Configuration: two of the four buffers are the same */
    SERIAL_PORT_ERROR_BYTE_ORDER,       /**< Configuration: byteOrder is not a defined value */
    SERIAL_PORT_ERROR_TX_BUFFER_SIZE,   /**< Configuration: txBuffer cannot hold one data byte */
    SERIAL_PORT_ERROR_RX_LENGTH_RANGE,  /**< Configuration: rxLengthMin is 0 or above rxLengthMax */
    SERIAL_PORT_ERROR_RX_BUFFER_SIZE,   /**< Configuration: rxBuffer cannot hold the longest packet */
    SERIAL_PORT_ERROR_RX_DATA_SIZE,     /**< Configuration: rxData cannot hold the longest data */
    SERIAL_PORT_ERROR_RX_READ_LIMIT,    /**< Configuration: rxReadLimit is below the size of two longest packets */
    SERIAL_PORT_ERROR_TX_LENGTH,        /**< Data to send is empty or does not fit into txBuffer */
    SERIAL_PORT_ERROR_TX_HARDWARE,      /**< SerialPortConfig_Send() reported an error */
    SERIAL_PORT_ERROR_READ_SIZE,        /**< The received data is longer than the memory for it. It can still be read */
    SERIAL_PORT_ERROR_DATA_CORRUPTED    /**< Bit error in the received data after the CRC check. The data is dropped */
} SerialPort_Status_t;

/** Byte order of the length and CRC fields */
typedef enum
{
    SERIAL_PORT_MSB_FIRST = 0,          /**< Most significant byte is sent first (big endian) */
    SERIAL_PORT_LSB_FIRST               /**< Least significant byte is sent first (little endian) */
} SerialPort_ByteOrder_t;

/** Result of SerialPortConfig_Receive(). The values differ from each other in 8 bits. */
typedef enum
{
    SERIAL_PORT_RX_EMPTY = 0x55AA,      /**< No byte is waiting */
    SERIAL_PORT_RX_BYTE  = 0x5AA5,      /**< One byte was read */
    SERIAL_PORT_RX_ERROR = 0x3CC3       /**< Receive error: framing, parity, noise or lost bytes */
} SerialPort_RxResult_t;

/** Settings of one serial port, given to SerialPort_Init() */
typedef struct
{
    /** Port number, passed to the functions in serial_port_config.c @range 0 .. SERIAL_PORT_ID_COUNT - 1 */
    SerialPort_Id_t id;

    /** Byte order of the length and CRC fields */
    SerialPort_ByteOrder_t byteOrder;

    /** Header of the packets to send */
    uint8_t txHeader[SERIAL_PORT_HEADER_SIZE];

    /** Memory in which the packet to send is built @range not NULL */
    uint8_t *txBuffer;

    /** Size of txBuffer in bytes: longest data to send + SERIAL_PORT_OVERHEAD_SIZE @range 10 .. 4294967295 */
    uint32_t txBufferSize;

    /** Header of the packets to receive */
    uint8_t rxHeader[SERIAL_PORT_HEADER_SIZE];

    /** Smallest valid length field @range 1 .. rxLengthMax */
    uint16_t rxLengthMin;

    /** Largest valid length field. Equal to rxLengthMin if the size is fixed @range rxLengthMin .. 65535 */
    uint16_t rxLengthMax;

    /** Memory in which the received packet is collected @range not NULL */
    uint8_t *rxBuffer;

    /** Size of rxBuffer in bytes: longest data to receive + SERIAL_PORT_OVERHEAD_SIZE @range rxLengthMax + 9 .. 4294967295 */
    uint32_t rxBufferSize;

    /** Memory for the data of the last valid packet, to be read with SerialPort_ReadData() @range not NULL */
    uint8_t *rxData;

    /** Memory for the mirror of rxData: the same bytes with all bits inverted @range not NULL */
    volatile uint8_t *rxDataMirror;

    /** Size of rxData and also of rxDataMirror in bytes @range rxLengthMax .. 4294967295 */
    uint32_t rxDataSize;

    /** Most bytes that one SerialPort_Receive() call reads. Has to be larger than the number of bytes that can wait
     *  in the UART driver, otherwise the newest packet can be left there @range 2 * (rxLengthMax + 9) .. 4294967295 */
    uint32_t rxReadLimit;

    /** SerialPort_Receive() calls without a valid packet until timeoutError is set. One packet must not take
     *  longer than this either, otherwise it is dropped. 0 switches both off */
    uint32_t rxTimeoutCalls;
} SerialPort_Config_t;

/** Result of the last SerialPort_Receive() call as separate flags */
typedef struct
{
    SerialPort_Flag_t dataValid;        /**< A valid packet was received. SerialPort_ReadData() returns the last one */
    SerialPort_Flag_t commError;        /**< At least one of the errors below is present */
    SerialPort_Flag_t noiseError;       /**< Bytes that do not belong to a packet were received */
    SerialPort_Flag_t lengthError;      /**< The length field is not within rxLengthMin .. rxLengthMax */
    SerialPort_Flag_t crcError;         /**< The received CRC differs from the calculated CRC */
    SerialPort_Flag_t timeoutError;     /**< No valid packet for rxTimeoutCalls calls. Stays set until the next valid packet */
    SerialPort_Flag_t overrunError;     /**< Several valid packets, only the last one was kept. Or rxReadLimit was reached */
    SerialPort_Flag_t hardwareError;    /**< SerialPortConfig_Receive() reported an error */
    SerialPort_Flag_t stateError;       /**< A bit error in the memory of the port was found, or it is not initialized */
} SerialPort_Flags_t;

/** Internal: variable with a mirror. A bit error is found by comparing both of them before the value is used. */
typedef struct
{
    volatile uint32_t value;            /**< Value of the variable */
    volatile uint32_t mirror;           /**< The same value with all bits inverted */
} SerialPort_Variable_t;

/**
 * One serial port. The application only reads flags, everything else is internal. volatile makes sure that the
 * variables and their mirrors are really read, otherwise the compiler could leave out the comparison.
 */
typedef struct
{
    SerialPort_Flags_t flags;           /**< Result of the last SerialPort_Receive() call */

    /** Internal: address of the settings in three copies, NULL if the settings are not valid. If one copy has a bit
     *  error, the other two are still equal. This way the right address is known and the port keeps working. */
    const SerialPort_Config_t *volatile config;
    const SerialPort_Config_t *volatile configMirror1; /**< Internal: second copy */
    const SerialPort_Config_t *volatile configMirror2; /**< Internal: third copy */

    /* The receiver starts again after a bit error in one of its variables, so one mirror for each of them is enough */
    SerialPort_Variable_t state;        /**< Internal: field being received, one of the STATE_ values in serial_port.c */
    SerialPort_Variable_t count;        /**< Internal: number of bytes in rxBuffer @range 0 .. rxBufferSize - 1 */
    SerialPort_Variable_t length;       /**< Internal: length field of the packet being received @range 0 .. rxLengthMax */
    SerialPort_Variable_t callsWithoutPacket; /**< Internal: calls since the last valid packet @range 0 .. rxTimeoutCalls */
    SerialPort_Variable_t callsInPacket; /**< Internal: calls since the header being received @range 0 .. rxTimeoutCalls */

    SerialPort_Variable_t unreadLength; /**< Internal: unread bytes in rxData, 0 if there are none @range 0 .. rxLengthMax */
} SerialPort_t;

/**
 * @brief Checks the settings and prepares a serial port object.
 *
 * The object only keeps the address of the settings. They have to be const, like
 * SerialPortConfig_Table, then they are in the flash and safe from bit errors.
 * The buffers must not be used by another object. The UART itself (baud rate,
 * pins) is set up by the application.
 *
 * @param[out] port    Object to prepare
 * @param[in]  config  Settings of the port, must stay valid as long as the object is used
 * @return SERIAL_PORT_OK, or the first error found. The object cannot be used after an error.
 */
SerialPort_Status_t SerialPort_Init(SerialPort_t *port, const SerialPort_Config_t *config);

/**
 * @brief Builds a packet around the data and sends it.
 * @param[in] port    Initialized object
 * @param[in] data    Data to send @range not NULL
 * @param[in] length  Number of data bytes @range 1 .. txBufferSize - SERIAL_PORT_OVERHEAD_SIZE
 * @return SERIAL_PORT_OK if the packet was passed to the hardware, otherwise the error
 */
SerialPort_Status_t SerialPort_Send(const SerialPort_t *port, const uint8_t *data, uint16_t length);

/**
 * @brief Handles all received bytes and updates port->flags. To be called periodically.
 *
 * If several valid packets have arrived since the last call, the last one is
 * kept and overrunError is set.
 *
 * @param[in,out] port  Initialized object
 * @return SERIAL_PORT_OK, also if there are errors: these are only in the flags. SERIAL_PORT_ERROR_NULL_POINTER, or
 *         SERIAL_PORT_ERROR_NOT_INITIALIZED together with stateError, if nothing could be received
 */
SerialPort_Status_t SerialPort_Receive(SerialPort_t *port);

/**
 * @brief Reads the data of the last valid packet. Every packet can be read once.
 *
 * To be called after SerialPort_Receive(), in the same task. Data that has not
 * been read is replaced when the next valid packet arrives.
 *
 * @param[in,out] port      Initialized object
 * @param[out]    data      Receives the data, only valid if the result is SERIAL_PORT_OK @range not NULL
 * @param[in]     dataSize  Size of data in bytes
 * @param[out]    length    Receives the number of data bytes, not changed if the result is not SERIAL_PORT_OK @range not NULL
 * @return SERIAL_PORT_OK if there was new data, SERIAL_PORT_NO_DATA if there was none, otherwise the error
 */
SerialPort_Status_t SerialPort_ReadData(SerialPort_t *port, uint8_t *data, uint32_t dataSize, uint16_t *length);

#endif /* SERIAL_PORT_H */
