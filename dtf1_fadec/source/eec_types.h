/**
 * @file  eec_types.h
 * @brief Types shared by the modules of the DTF-1 EEC application software and its interface to the operating software.
 */
#ifndef EEC_TYPES_H
#define EEC_TYPES_H

#include <stdbool.h>
#include <stdint.h>

/** Sensor wired to this channel */
#define SENSOR_OWN (0U)
/** Sensor of the other channel, received over the cross channel data link (CCDL) */
#define SENSOR_CROSS (1U)
/** Number of sensors per signal */
#define SENSOR_COUNT (2U)

/** Fan speed, % */
#define SIGNAL_N1 (0U)
/** Core speed, % */
#define SIGNAL_N2 (1U)
/** Interturbine temperature, degC */
#define SIGNAL_ITT (2U)
/** Compressor discharge pressure, kPa */
#define SIGNAL_PS3 (3U)
/** Thrust lever angle, deg */
#define SIGNAL_TLA (4U)
/** Number of signals */
#define SIGNAL_COUNT (5U)
/** Number of spools. SIGNAL_N1 and SIGNAL_N2 are the spool numbers, too */
#define SPOOL_COUNT (2U)

/** Fault word: first bit of the sensor faults, bit = 2 * signal + sensor */
#define FAULT_BIT_SENSOR (0U)
/** Fault word: first bit of the lost signals, bit = FAULT_BIT_LOST + signal */
#define FAULT_BIT_LOST (10U)
/** Fault word: first bit of the sensor disagreements, bit = FAULT_BIT_DISAGREEMENT + signal */
#define FAULT_BIT_DISAGREEMENT (15U)
/** Fault word: the engine starts or runs without a passed overspeed protection test */
#define FAULT_BIT_OVERSPEED_TEST (20U)
/** Fault word: no valid data from the other channel */
#define FAULT_BIT_CROSS_DATA (21U)
/** Fault word: channel hardware or operating software faulty */
#define FAULT_BIT_PLATFORM (22U)
/** Fault word: the fuel metering valve did not follow since the last MODE_OFF */
#define FAULT_BIT_FUEL_VALVE (23U)

/** IEEE 754 single precision number */
typedef float float32_t;

/** Value with its validity */
typedef struct
{
    float32_t value;   /**< Value in the unit of the signal @range See the signal limits */
    bool      isValid; /**< false: the value must not be used @range false, true */
} sample_t;

/** Mode of the engine */
typedef enum
{
    MODE_OFF   = 0, /**< Master switch OFF, fuel closed */
    MODE_TEST  = 1, /**< Test of the overspeed protection */
    MODE_CRANK = 2, /**< The starter turns the engine */
    MODE_LIGHT = 3, /**< Fuel and ignition are on, light-off is expected */
    MODE_ACCEL = 4, /**< Acceleration to idle */
    MODE_RUN   = 5, /**< Closed loop thrust control */
    MODE_ABORT = 6  /**< Fuel closed by a protection until the master switch is OFF */
} engineMode_t;

/** Reason of the last transition to MODE_ABORT */
typedef enum
{
    ABORT_NONE       = 0, /**< No abort since the last start command */
    ABORT_TEST       = 1, /**< Overspeed protection test not passed in time */
    ABORT_CRANK      = 2, /**< Light-off speed not reached in time */
    ABORT_LIGHT      = 3, /**< No light-off in time */
    ABORT_HUNG       = 4, /**< Idle speed not reached in time */
    ABORT_HOT        = 5, /**< ITT start limit exceeded or ITT lost during a start */
    ABORT_NO_CONTROL = 6, /**< No channel is able to control the engine */
    ABORT_OVERSPEED  = 7, /**< Overspeed protection tripped */
    ABORT_FLAMEOUT   = 8, /**< N2 below the self-sustaining speed */
    ABORT_BAD_MODE   = 9  /**< Mode variable had no defined value */
} abortReason_t;

/** Health of a channel. A smaller value is better */
typedef enum
{
    HEALTH_GOOD        = 0, /**< No fault that affects control */
    HEALTH_DEGRADED    = 1, /**< Able to control, but less redundant than a good channel */
    HEALTH_VALVE_FAULT = 2, /**< The fuel flow keeps its last value, better than an engine without control */
    HEALTH_FAILED      = 3  /**< Not able to control the engine */
} channelHealth_t;

/** Data that the channels exchange over the CCDL in every cycle */
typedef struct
{
    channelHealth_t health;      /**< Health of the sending channel @range HEALTH_GOOD .. HEALTH_FAILED */
    engineMode_t    mode;        /**< Engine mode of the sending channel @range MODE_OFF .. MODE_ABORT */
    float32_t       fuelFlow;    /**< Fuel flow command of the sending channel, kg/h @range 0.0 .. 600.0 */
    bool            isInControl; /**< true: the sending channel drives the actuators @range false, true */
    bool            isReceiving; /**< true: the sending channel receives valid data from the other channel @range false, true */
    abortReason_t   abortReason; /**< Reason of the last abort @range ABORT_NONE .. ABORT_BAD_MODE */
} channelData_t;

/** Inputs of one cycle, written by the operating software */
typedef struct
{
    sample_t      sensors[SIGNAL_COUNT][SENSOR_COUNT]; /**< Sensor samples @range See sample_t */
    bool          isMasterOn;            /**< Engine master switch @range false, true */
    bool          isPlatformOk;          /**< Built-in test of the channel hardware and operating software passed @range false, true */
    bool          isFuelValveOk;         /**< Fuel metering valve follows the command of this channel @range false, true */
    bool          isOverspeedCoilOn;     /**< Current flows in the overspeed solenoid coil of this channel @range false, true */
    bool          isCrossInControl;      /**< Wired discrete: the other channel drives the actuators @range false, true */
    bool          isCrossDataValid;      /**< crossData is new and its CRC is right @range false, true */
    channelData_t crossData;             /**< Data of the other channel @range See channelData_t */
} eecInputs_t;

/** Outputs of one cycle, read by the operating software */
typedef struct
{
    bool          isFuelValveOpen;   /**< Shut-off valve: true opens @range false, true */
    bool          isIgnitionOn;      /**< Ignition exciter @range false, true */
    bool          isStarterOn;       /**< Starter @range false, true */
    bool          isOverspeedCoilOn; /**< Overspeed solenoid coil of this channel: true shuts off the fuel @range false, true */
    float32_t     fuelFlow;          /**< Fuel metering valve command, kg/h @range 0.0 .. 600.0 */
    channelData_t ownData;           /**< For the other channel, abortReason also for the aircraft, isInControl also as discrete @range See channelData_t */
    uint32_t      faults;            /**< Fault word, one bit per fault, see FAULT_BIT_x @range 0 .. 0x00FFFFFF */
} eecOutputs_t;

#endif /* EEC_TYPES_H */
