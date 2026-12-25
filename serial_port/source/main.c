/**
 * @file  main.c
 * @brief Example application for the MIMXRT1170-EVKB: tries the serial port driver with the PC tool in gui/.
 *
 * Both ports do the same:
 *   - every 10 ms the received data is read and sent back in a packet,
 *   - when an error flag appears, its name is sent in a packet,
 *   - every second a counter is sent in a packet.
 *
 * The user LED changes every second. If it stays on, the settings of a port are
 * not valid: stop the program with the debugger and look at main().
 */
#include "board.h"
#include "clock_config.h"
#include "pin_mux.h"
#include "serial_port_config.h"
#include "uart_driver.h"

#ifdef TIMING_TEST
#include "timing_test.h"
#endif

#include <string.h>

#define UART0_BAUD_RATE     (115200U)                        /* Baud rate of UART0. Select the same one in the PC tool */
#define UART1_BAUD_RATE     (115200U)                        /* Baud rate of UART1 */
#define STEPS_PER_SECOND    (100U)                           /* Number of step10ms() calls in one second */
#define RX_DATA_SIZE        (SERIAL_PORT_UART0_RX_DATA_SIZE) /* Longest received data in bytes, UART1 receives less */
#define COUNTER_FIRST_DIGIT (7U)                             /* Position of the first digit in the text of the counter packet */
#define COUNTER_LAST_DIGIT  (11U)                            /* Position of the last digit, which is also the last character */

static void step10ms(void);
static void handlePort(serialPort_t *port);
static void sendText(const serialPort_t *port, const char *text);
static void reportFlag(const serialPort_t *port, serialPortFlag_t flag, serialPortFlag_t previousFlag, const char *name);
static void sendCounter(const serialPort_t *port, uint32_t counter);

/* Entry of the interrupt vector table in startup_mimxrt1176_cm7.c */
void SysTick_Handler(void);

static serialPort_t      uart0;      /* Port on UART0 */
static serialPort_t      uart1;      /* Port on UART1 */
static volatile uint32_t timerTicks; /* Changes every 10 ms */

int main(void)
{
    serialPortStatus_t port0Status;   /* Result of the settings of UART0 */
    serialPortStatus_t port1Status;   /* Result of the settings of UART1 */
    uartFlag_t         isUart0Ready;  /* UART_TRUE if UART0 could be set up */
    uartFlag_t         isUart1Ready;  /* UART_TRUE if UART1 could be set up */
    uint32_t           tickCount;     /* timerTicks now */
    uint32_t           lastTick = 0U; /* timerTicks at the last step10ms() call */

    BOARD_ConfigMPU();
    BOARD_InitPins();
    BOARD_BootClockRUN();

    port0Status  = serialPortInit(&uart0, &serialPortConfigTable[SERIAL_PORT_ID_UART0]);
    port1Status  = serialPortInit(&uart1, &serialPortConfigTable[SERIAL_PORT_ID_UART1]);
    isUart0Ready = uartInit(UART_CHANNEL_0, UART0_BAUD_RATE);
    isUart1Ready = uartInit(UART_CHANNEL_1, UART1_BAUD_RATE);

    if ((port0Status != SERIAL_PORT_OK) || (port1Status != SERIAL_PORT_OK) || (isUart0Ready != UART_TRUE) ||
        (isUart1Ready != UART_TRUE))
    {
        GPIO_PinWrite(BOARD_USER_LED_GPIO, BOARD_USER_LED_GPIO_PIN, 1U);
        for (;;)
        {
            /* The settings are not valid. The four variables above show which ones. */
        }
    }

#ifdef TIMING_TEST
    timingTestRun(&uart0); /* Does not return. See "Süre ölçümü" in README.md */
#endif

    (void)SysTick_Config(SystemCoreClock / STEPS_PER_SECOND);

    for (;;)
    {
        tickCount = timerTicks;

        if (tickCount != lastTick)
        {
            lastTick = tickCount;
            step10ms();
        }
    }
}

/**
 * @brief Interrupt of the system timer, every 10 ms.
 */
void SysTick_Handler(void)
{
    timerTicks++;
    SDK_ISR_EXIT_BARRIER;
}

/**
 * @brief Work of 10 ms.
 */
static void step10ms(void)
{
    static uint32_t steps   = 0U; /* Steps since the last counter packet @range 0 .. STEPS_PER_SECOND */
    static uint32_t seconds = 0U; /* Seconds since the start */

    handlePort(&uart0);
    handlePort(&uart1);

    steps++;
    if (steps >= STEPS_PER_SECOND)
    {
        steps = 0U;
        seconds++;
        sendCounter(&uart0, seconds);
        sendCounter(&uart1, seconds);
        GPIO_PinWrite(BOARD_USER_LED_GPIO, BOARD_USER_LED_GPIO_PIN, (uint8_t)(seconds % 2U));
    }
}

/**
 * @brief Receives, and answers new data and new error flags.
 *
 * If the send buffer is full, the answer is dropped.
 *
 * @param[in,out] port  Initialized serial port object
 */
static void handlePort(serialPort_t *port)
{
    serialPortFlags_t  previous;           /* Flags of the previous call */
    serialPortFlags_t  flags;              /* Flags of this call */
    serialPortStatus_t readStatus;         /* Result of reading the data */
    uint8_t            data[RX_DATA_SIZE]; /* Received data */
    uint16_t           length = 0U;        /* Number of received data bytes @range 0 .. RX_DATA_SIZE */

    (void)serialPortGetFlags(port, &previous);
    (void)serialPortReceive(port);
    (void)serialPortGetFlags(port, &flags);
    readStatus = serialPortReadData(port, data, (uint32_t)sizeof(data), &length);

    if (readStatus == SERIAL_PORT_OK)
    {
        (void)serialPortSend(port, data, length);
    }
    else if (readStatus != SERIAL_PORT_NO_DATA)
    {
        sendText(port, "dataLost");
    }
    else
    {
        /* No packet was received */
    }

    reportFlag(port, flags.noiseError, previous.noiseError, "noiseError");
    reportFlag(port, flags.lengthError, previous.lengthError, "lengthError");
    reportFlag(port, flags.crcError, previous.crcError, "crcError");
    reportFlag(port, flags.timeoutError, previous.timeoutError, "timeoutError");
    reportFlag(port, flags.overrunError, previous.overrunError, "overrunError");
    reportFlag(port, flags.hardwareError, previous.hardwareError, "hardwareError");
    reportFlag(port, flags.stateError, previous.stateError, "stateError");
}

/**
 * @brief Sends the name of an error flag if the flag was not set in the previous call.
 * @param[in] port          Initialized serial port object
 * @param[in] flag          Flag now
 * @param[in] previousFlag  Flag in the previous call
 * @param[in] name          Name of the flag @range not NULL
 */
static void reportFlag(const serialPort_t *port, serialPortFlag_t flag, serialPortFlag_t previousFlag, const char *name)
{
    if ((flag != SERIAL_PORT_FALSE) && (previousFlag != SERIAL_PORT_TRUE))
    {
        sendText(port, name);
    }
}

/**
 * @brief Sends a text in a packet.
 * @param[in] port  Initialized serial port object
 * @param[in] text  Text to send @range not NULL
 */
static void sendText(const serialPort_t *port, const char *text)
{
    (void)serialPortSend(port, (const uint8_t *)text, (uint16_t)strlen(text));
}

/**
 * @brief Sends the text "RT1170 " and the last five digits of a counter.
 * @param[in] port     Initialized serial port object
 * @param[in] counter  Number to send
 */
static void sendCounter(const serialPort_t *port, uint32_t counter)
{
    static const char digits[] = "0123456789";   /* Characters of the digits */
    char              text[]   = "RT1170 00000"; /* Text of the packet */
    uint32_t          rest     = counter;        /* Digits that are not written yet */
    uint32_t          i;                         /* Position of the digit @range COUNTER_FIRST_DIGIT .. COUNTER_LAST_DIGIT */

    for (i = COUNTER_LAST_DIGIT; i >= COUNTER_FIRST_DIGIT; i--)
    {
        text[i] = digits[rest % 10U];
        rest   /= 10U;
    }

    sendText(port, text);
}
