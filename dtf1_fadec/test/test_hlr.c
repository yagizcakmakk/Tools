/**
 * @file  test_hlr.c
 * @brief High-level tests of one channel. Only eecAppInit(), eecAppStep(), the inputs and the outputs are used.
 */
#include "eec_app.h"
#include "test.h"

#define BIT(number) ((uint32_t)1U << (number))
#define BIT_LOST(signal) BIT(10U + (signal))
#define BIT_DIFFERENT(signal) BIT(15U + (signal))

/* Table S-1 of the SRD: smallest, largest, largest step, tolerance, normal value during MODE_ACCEL */
static const struct
{
    float32_t min;
    float32_t max;
    float32_t step;
    float32_t tolerance;
    float32_t normal;
} limits[SIGNAL_COUNT] = {{0.0F, 130.0F, 3.0F, 3.0F, 16.0F},
                          {0.0F, 130.0F, 3.0F, 3.0F, 40.0F},
                          {-60.0F, 1200.0F, 20.0F, 40.0F, 400.0F},
                          {10.0F, 2500.0F, 100.0F, 50.0F, 512.0F},
                          {-2.0F, 82.0F, 10.0F, 3.0F, 16.0F}};

static eecApp_t    app; /* Never read or written here, only handed over */
static eecInputs_t in;
static eecOutputs_t out;

/* The coil current follows the command one cycle later */
static void step(uint32_t cycles)
{
    for (uint32_t i = 0U; i < cycles; i++)
    {
        in.isOverspeedCoilOn = out.isOverspeedCoilOn;
        eecAppStep(&app, &in, &out);
    }
}

static void setSignal(uint32_t signal, float32_t own, float32_t cross)
{
    in.sensors[signal][SENSOR_OWN]   = (sample_t){own, true};
    in.sensors[signal][SENSOR_CROSS] = (sample_t){cross, true};
}

/* Moves both sensors of a signal in steps that are always allowed */
static void moveSignal(uint32_t signal, float32_t target)
{
    const float32_t start = in.sensors[signal][SENSOR_OWN].value;
    const uint32_t  steps = 1U + (uint32_t)(fabsf(target - start) / (0.9F * limits[signal].step));

    for (uint32_t i = 1U; i <= steps; i++)
    {
        const float32_t value = (i == steps) ? target : (start + ((target - start) * (float32_t)i / (float32_t)steps));

        setSignal(signal, value, value);
        step(1U);
    }
}

/* Channel A after power-up: engine at rest, sensors healthy, the other channel is good and in standby */
static void powerUp(void)
{
    memset(&in, 0, sizeof(in));
    memset(&out, 0, sizeof(out));
    setSignal(SIGNAL_N1, 0.0F, 0.0F);
    setSignal(SIGNAL_N2, 0.0F, 0.0F);
    setSignal(SIGNAL_ITT, 15.0F, 15.0F);
    setSignal(SIGNAL_PS3, 101.0F, 101.0F);
    setSignal(SIGNAL_TLA, 0.0F, 0.0F);
    in.isPlatformOk     = true;
    in.isFuelValveOk    = true;
    in.isCrossDataValid = true;
    in.crossData        = (channelData_t){HEALTH_GOOD, MODE_OFF, 0.0F, false, true, ABORT_NONE};
    memset(&app, 0x43, sizeof(app)); /* The memory has any content before the call. As a number: 195.3 */
    eecAppInit(&app, true);
}

/* Normal start of channel A up to the given mode */
static void goTo(engineMode_t mode)
{
    powerUp();
    step(100U);
    if (mode >= MODE_TEST)
    {
        in.isMasterOn = true;
        step(1U);
    }
    if (mode >= MODE_CRANK)
    {
        step(50U);
        moveSignal(SIGNAL_N2, 10.0F);
    }
    if (mode >= MODE_LIGHT)
    {
        moveSignal(SIGNAL_N2, 20.0F);
    }
    if (mode >= MODE_ACCEL)
    {
        moveSignal(SIGNAL_ITT, 400.0F);
        moveSignal(SIGNAL_N2, 40.0F);
        moveSignal(SIGNAL_N1, 16.0F);
        moveSignal(SIGNAL_PS3, 512.0F);
        moveSignal(SIGNAL_TLA, 16.0F);
    }
    if (mode >= MODE_RUN)
    {
        moveSignal(SIGNAL_N2, 60.0F);
    }
    if (mode >= MODE_ABORT)
    {
        moveSignal(SIGNAL_N2, 49.0F);
    }
    CHECK(out.ownData.mode == mode);
}

/* Steady point in MODE_RUN: N2 = 90 %, N1 = 80 %, lever at 50 deg (demand 80 %), no limit active */
static void goToCruise(void)
{
    goTo(MODE_RUN);
    moveSignal(SIGNAL_N2, 90.0F);
    moveSignal(SIGNAL_PS3, 1400.0F);
    moveSignal(SIGNAL_N1, 80.0F);
    /* The fuel flow rises to the middle of its range */
    moveSignal(SIGNAL_TLA, 78.0F);
    for (uint32_t i = 0U; (i < 1000U) && (out.fuelFlow < 300.0F); i++)
    {
        step(1U);
    }
    moveSignal(SIGNAL_TLA, 50.0F);
    step(1U);
    CHECK((out.fuelFlow > 290.0F) && (out.fuelFlow < 330.0F));
}

/* Fuel flow change of one cycle with steady signals */
static float32_t fuelChange(void)
{
    float32_t last;

    step(1U);
    last = out.fuelFlow;
    step(1U);
    return out.fuelFlow - last;
}

static bool areOff(void)
{
    return !out.isFuelValveOpen && !out.isIgnitionOn && !out.isStarterOn && (fabsf(out.fuelFlow) <= 0.0F);
}

static bool isAborted(abortReason_t reason)
{
    return (out.ownData.mode == MODE_ABORT) && (out.ownData.abortReason == reason);
}

static void TC_HLR_001(void)
{
    goToCruise();
    CHECK(out.isFuelValveOpen);
    in.isMasterOn = false;
    step(1U);
    CHECK(areOff() && (out.ownData.mode == MODE_OFF));
}

static void TC_HLR_002(void)
{
    /* Restart of the channel while the engine runs. Two contents of the memory: as numbers NaN and 195.3 */
    static const int patterns[] = {0xFF, 0x43};

    for (uint32_t i = 0U; i < COUNT_OF(patterns); i++)
    {
        goToCruise();
        memset(&out, patterns[i], sizeof(out));
        memset(&app, patterns[i], sizeof(app));
        eecAppInit(&app, true);
        in.isOverspeedCoilOn = false;
        eecAppStep(&app, &in, &out);
        CHECK(areOff() && !out.isOverspeedCoilOn && !out.ownData.isInControl);
        CHECK((out.ownData.mode == MODE_OFF) && (out.ownData.abortReason == ABORT_NONE) && (out.ownData.health == HEALTH_FAILED));
        CHECK_NEAR(out.ownData.fuelFlow, 0.0F, 0.0F);
    }
}

static void TC_HLR_003(void)
{
    powerUp();
    step(99U);
    CHECK((out.faults & 0x7FFFU) == 0x7FFFU);
    CHECK(!out.ownData.isInControl);
    step(1U);
    CHECK(out.faults == 0U);
    /* The health of the last cycle decides, so the channel is in control one cycle later */
    CHECK(!out.ownData.isInControl);
    step(1U);
    CHECK(out.ownData.isInControl);
}

static void TC_HLR_004(void)
{
    /* Range ends in MODE_OFF, where steps are allowed */
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        goTo(MODE_OFF);
        setSignal(s, limits[s].min, limits[s].min);
        step(5U);
        setSignal(s, limits[s].max, limits[s].max);
        step(5U);
        CHECK((out.faults & 0x7FFFU) == 0U);
        in.sensors[s][SENSOR_OWN].value = BELOW(limits[s].min);
        step(5U);
        CHECK((out.faults & 0x7FFFU) == BIT(2U * s));
        in.sensors[s][SENSOR_OWN].value   = limits[s].max;
        in.sensors[s][SENSOR_CROSS].value = ABOVE(limits[s].max);
        step(5U);
        CHECK((out.faults & 0x7FFFU) == (((uint32_t)3U << (2U * s)) | BIT_LOST(s)));
    }
}

static void TC_HLR_005(void)
{
    /* Not a number and samples marked as invalid */
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        goTo(MODE_ACCEL);
        in.sensors[s][SENSOR_CROSS].value = NAN;
        step(5U);
        CHECK(out.faults == BIT((2U * s) + 1U));
        goTo(MODE_ACCEL);
        in.sensors[s][SENSOR_OWN].isValid = false;
        step(5U);
        CHECK(out.faults == BIT(2U * s));
    }
}

static void TC_HLR_006(void)
{
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        const float32_t normal = limits[s].normal;

        goTo(MODE_ACCEL);
        CHECK_NEAR(in.sensors[s][SENSOR_OWN].value, normal, 0.0F);
        for (uint32_t i = 0U; i < 10U; i++)
        {
            const float32_t value = normal + (((i % 2U) == 0U) ? limits[s].step : 0.0F);

            setSignal(s, value, value);
            step(1U);
        }
        CHECK(out.faults == 0U);
        in.sensors[s][SENSOR_OWN].value = normal + limits[s].step + 0.01F;
        step(4U);
        CHECK((out.faults & 0x3FFU) == 0U);
        step(1U);
        CHECK((out.faults & 0x3FFU) == BIT(2U * s));
    }
}

/* N2 of the own sensor is invalid in one of "period" cycles. Returns true if the sensor is reported as faulty */
static bool isFaultFound(uint32_t period)
{
    goTo(MODE_ACCEL);
    for (uint32_t i = 0U; i < 6000U; i++)
    {
        in.sensors[SIGNAL_N2][SENSOR_OWN].isValid = ((i % period) != 0U);
        step(1U);
        if ((out.faults & BIT(2U)) != 0U)
        {
            return true;
        }
    }
    return false;
}

static void TC_HLR_007(void)
{
    /* 4 bad cycles are not enough, 5 are */
    goTo(MODE_ACCEL);
    in.sensors[SIGNAL_N2][SENSOR_OWN].isValid = false;
    step(4U);
    CHECK(out.faults == 0U);
    step(1U);
    CHECK(out.faults == BIT(2U));
    /* Intermittent fault: the limit is 1 of 21 cycles */
    CHECK(isFaultFound(20U));
    CHECK(!isFaultFound(22U));
}

static void TC_HLR_008(void)
{
    /* A sensor fault stays until the engine is off, also if the sensor looks good again for a long time */
    goTo(MODE_ACCEL);
    in.sensors[SIGNAL_N2][SENSOR_OWN].isValid = false;
    step(5U);
    in.sensors[SIGNAL_N2][SENSOR_OWN].isValid = true;
    step(1000U);
    CHECK((out.ownData.mode == MODE_ACCEL) && (out.faults == BIT(2U)));
    in.isMasterOn = false;
    step(1U);
    step(99U);
    CHECK(out.faults == BIT(2U));
    step(1U);
    CHECK(out.faults == 0U);
}

static void TC_HLR_009(void)
{
    static const uint32_t signal[] = {SIGNAL_ITT, SIGNAL_PS3, SIGNAL_TLA};

    for (uint32_t i = 0U; i < COUNT_OF(signal); i++)
    {
        const uint32_t  s     = signal[i];
        const float32_t value = limits[s].normal * 0.5F;

        goToCruise();
        in.sensors[s][SENSOR_OWN].isValid   = false;
        in.sensors[s][SENSOR_CROSS].isValid = false;
        step(5U);
        CHECK((out.faults & BIT_LOST(s)) != 0U);
        /* The difference is a little larger than the tolerance, then equal to it */
        setSignal(s, value, value + limits[s].tolerance + 0.01F);
        step(300U);
        CHECK((out.faults & BIT_LOST(s)) != 0U);
        setSignal(s, value, value + limits[s].tolerance);
        step(99U);
        CHECK((out.faults & BIT_LOST(s)) != 0U);
        step(1U);
        CHECK(out.faults == 0U);
    }
}

static void TC_HLR_010(void)
{
    /* N2: the fuel flow in MODE_ACCEL shows the selected value */
    goTo(MODE_ACCEL);
    setSignal(SIGNAL_N2, 41.0F, 39.0F);
    step(1U);
    CHECK_NEAR(out.fuelFlow, 65.0F + (30.0F / 18.0F), 0.01F);
    setSignal(SIGNAL_N2, 38.0F, 40.0F);
    step(1U);
    CHECK_NEAR(out.fuelFlow, 65.0F, 0.01F);
    /* ITT: the higher one ends the start */
    goTo(MODE_ACCEL);
    moveSignal(SIGNAL_ITT, 590.0F);
    setSignal(SIGNAL_ITT, 590.0F, 601.0F);
    step(1U);
    CHECK(isAborted(ABORT_HOT));
    /* PS3: the lower one gives the largest fuel flow, 0.40 * 700 */
    goToCruise();
    moveSignal(SIGNAL_TLA, 78.0F);
    moveSignal(SIGNAL_PS3, 740.0F);
    setSignal(SIGNAL_PS3, 740.0F, 700.0F);
    step(1U);
    CHECK_NEAR(out.fuelFlow, 280.0F, 0.01F);
    /* TLA: the lower one. The demand of the higher one is above N1, the demand of the lower one below */
    goToCruise();
    setSignal(SIGNAL_TLA, 51.0F, 49.0F);
    CHECK(fuelChange() < -0.1F);
    setSignal(SIGNAL_TLA, 51.0F, 51.0F);
    CHECK(fuelChange() > 0.1F);
    /* N1: the higher one */
    goToCruise();
    setSignal(SIGNAL_N1, 79.0F, 81.0F);
    CHECK_NEAR(fuelChange(), -0.25F, 0.01F);
    setSignal(SIGNAL_N1, 79.0F, 79.0F);
    CHECK_NEAR(fuelChange(), 0.25F, 0.01F);
}

static void TC_HLR_011(void)
{
    /* One sensor without a good sample: the other one counts in the same cycle */
    goTo(MODE_ACCEL);
    setSignal(SIGNAL_N2, 41.0F, 39.0F);
    in.sensors[SIGNAL_N2][SENSOR_OWN].isValid = false;
    step(1U);
    CHECK_NEAR(out.fuelFlow, 64.0F, 0.01F);
    setSignal(SIGNAL_N2, 39.0F, 41.0F);
    in.sensors[SIGNAL_N2][SENSOR_CROSS].isValid = false;
    step(1U);
    CHECK_NEAR(out.fuelFlow, 64.0F, 0.01F);
    /* No good sample: the last value stays, until the signal is lost in the 5th cycle */
    in.sensors[SIGNAL_N2][SENSOR_OWN]   = (sample_t){0.0F, false};
    in.sensors[SIGNAL_N2][SENSOR_CROSS] = (sample_t){0.0F, false};
    for (uint32_t i = 1U; i <= 3U; i++)
    {
        step(1U);
        CHECK_NEAR(out.fuelFlow, 64.0F, 0.01F);
        CHECK((out.faults & BIT_LOST(SIGNAL_N2)) == 0U);
    }
    step(2U);
    CHECK((out.faults & BIT_LOST(SIGNAL_N2)) != 0U);
    CHECK(areOff() && (out.ownData.health == HEALTH_FAILED));
}

static void TC_HLR_012(void)
{
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        const float32_t normal   = limits[s].normal;
        const uint32_t  expected = BIT_DIFFERENT(s) | ((s == SIGNAL_PS3) ? BIT_LOST(s) : 0U);

        goTo(MODE_ACCEL);
        setSignal(s, normal - (limits[s].tolerance / 2.0F), normal + (limits[s].tolerance / 2.0F));
        step(200U);
        CHECK(out.faults == 0U);
        in.sensors[s][SENSOR_CROSS].value += 0.01F;
        step(4U);
        CHECK(out.faults == 0U);
        step(1U);
        CHECK(out.faults == expected);
        in.sensors[s][SENSOR_CROSS].value -= 0.01F;
        step(99U);
        CHECK(out.faults == expected);
        step(1U);
        CHECK(out.faults == 0U);
    }
}

static void TC_HLR_013(void)
{
    goToCruise();
    setSignal(SIGNAL_N1, 107.0F, 107.0F);
    setSignal(SIGNAL_N2, 106.0F, 106.0F);
    step(4U);
    CHECK(!out.isOverspeedCoilOn);
    goToCruise();
    setSignal(SIGNAL_N1, ABOVE(107.0F), ABOVE(107.0F));
    step(2U);
    CHECK(!out.isOverspeedCoilOn);
    step(1U);
    CHECK(out.isOverspeedCoilOn);
    goToCruise();
    setSignal(SIGNAL_N2, ABOVE(106.0F), ABOVE(106.0F));
    step(2U);
    CHECK(!out.isOverspeedCoilOn);
    step(1U);
    CHECK(out.isOverspeedCoilOn);
    /* The channel is switched on during an overspeed: also 3 cycles */
    powerUp();
    setSignal(SIGNAL_N2, 110.0F, 110.0F);
    step(2U);
    CHECK(!out.isOverspeedCoilOn);
    step(1U);
    CHECK(out.isOverspeedCoilOn);
}

static void TC_HLR_014(void)
{
    /* One sensor reads too high: no trip and no shutdown. The other channel is not better, so this one stays in control */
    goToCruise();
    in.crossData.health                     = HEALTH_DEGRADED;
    in.sensors[SIGNAL_N1][SENSOR_OWN].value = 129.0F;
    step(300U);
    CHECK(!out.isOverspeedCoilOn && (out.ownData.mode == MODE_RUN) && out.isFuelValveOpen);
    goToCruise();
    in.crossData.health                       = HEALTH_DEGRADED;
    in.sensors[SIGNAL_N2][SENSOR_CROSS].value = 129.0F;
    step(300U);
    CHECK(!out.isOverspeedCoilOn && (out.ownData.mode == MODE_RUN) && out.isFuelValveOpen);
    /* The other sensor has no signal: it must not prevent the trip */
    goToCruise();
    setSignal(SIGNAL_N1, 0.0F, 108.0F);
    step(3U);
    CHECK(out.isOverspeedCoilOn);
    goToCruise();
    setSignal(SIGNAL_N2, 108.0F, 19.9F);
    step(3U);
    CHECK(out.isOverspeedCoilOn);
    goToCruise();
    setSignal(SIGNAL_N2, 108.0F, 90.0F);
    in.sensors[SIGNAL_N2][SENSOR_CROSS].isValid = false;
    step(3U);
    CHECK(out.isOverspeedCoilOn);
    /* 20 % is a usable sensor */
    goToCruise();
    setSignal(SIGNAL_N1, 20.0F, 108.0F);
    step(20U);
    CHECK(!out.isOverspeedCoilOn);
    /* No usable sensor */
    goToCruise();
    setSignal(SIGNAL_N1, 10.0F, NAN);
    step(20U);
    CHECK(!out.isOverspeedCoilOn);
}

static void TC_HLR_015(void)
{
    /* A standby channel and a failed channel protect the engine, too */
    goToCruise();
    in.crossData        = (channelData_t){HEALTH_GOOD, MODE_RUN, 300.0F, true, true, ABORT_NONE};
    in.isCrossInControl = true;
    in.sensors[SIGNAL_TLA][SENSOR_OWN].isValid = false;
    step(10U);
    CHECK(!out.ownData.isInControl && (out.ownData.mode == MODE_RUN));
    setSignal(SIGNAL_N2, 107.0F, 107.0F);
    step(3U);
    CHECK(out.isOverspeedCoilOn);
    goToCruise();
    in.isPlatformOk = false;
    step(1U);
    CHECK(out.ownData.health == HEALTH_FAILED);
    setSignal(SIGNAL_N1, 108.0F, 108.0F);
    step(3U);
    CHECK(out.isOverspeedCoilOn);
}

static void TC_HLR_016(void)
{
    goToCruise();
    setSignal(SIGNAL_N1, 108.0F, 108.0F);
    step(3U);
    CHECK(out.isOverspeedCoilOn && isAborted(ABORT_OVERSPEED) && areOff());
    setSignal(SIGNAL_N1, 0.0F, 0.0F);
    step(3000U);
    CHECK(out.isOverspeedCoilOn && isAborted(ABORT_OVERSPEED));
    in.isMasterOn = false;
    step(2U);
    CHECK(!out.isOverspeedCoilOn && (out.ownData.mode == MODE_OFF));
}

static void TC_HLR_017(void)
{
    /* Test of the protection: trip command from the 3rd cycle on, 50 cycles long, then off */
    goTo(MODE_TEST);
    step(2U);
    CHECK(!out.isOverspeedCoilOn);
    step(1U);
    CHECK(out.isOverspeedCoilOn);
    step(46U);
    CHECK(out.isOverspeedCoilOn && (out.ownData.mode == MODE_TEST));
    step(1U);
    CHECK(out.ownData.mode == MODE_CRANK);
    step(1U);
    CHECK(!out.isOverspeedCoilOn && ((out.faults & BIT(20U)) == 0U));
}

static void TC_HLR_018(void)
{
    /* The coil gets no current */
    goTo(MODE_TEST);
    for (uint32_t i = 0U; i < 49U; i++)
    {
        in.isOverspeedCoilOn = false;
        eecAppStep(&app, &in, &out);
    }
    CHECK(out.ownData.mode == MODE_TEST);
    in.isOverspeedCoilOn = false;
    eecAppStep(&app, &in, &out);
    CHECK(isAborted(ABORT_TEST) && areOff());
    /* Current only before the trip command */
    goTo(MODE_TEST);
    for (uint32_t i = 0U; i < 50U; i++)
    {
        in.isOverspeedCoilOn = (i < 2U);
        eecAppStep(&app, &in, &out);
    }
    CHECK(isAborted(ABORT_TEST) && areOff());
    /* The current is always there */
    powerUp();
    in.isOverspeedCoilOn = true;
    for (uint32_t i = 0U; i < 100U; i++)
    {
        eecAppStep(&app, &in, &out);
    }
    in.isMasterOn = true;
    for (uint32_t i = 0U; i < 51U; i++)
    {
        eecAppStep(&app, &in, &out);
    }
    CHECK(isAborted(ABORT_TEST) && areOff());
}

static bool areCommands(bool isFuelValveOpen, bool isIgnitionOn, bool isStarterOn)
{
    return (out.isFuelValveOpen == isFuelValveOpen) && (out.isIgnitionOn == isIgnitionOn) && (out.isStarterOn == isStarterOn);
}

static void TC_HLR_019(void)
{
    goTo(MODE_OFF);
    CHECK(areCommands(false, false, false));
    goTo(MODE_TEST);
    CHECK(areCommands(false, false, false));
    goTo(MODE_CRANK);
    CHECK(areCommands(false, false, true));
    goTo(MODE_LIGHT);
    CHECK(areCommands(true, true, true));
    goTo(MODE_ACCEL);
    CHECK(areCommands(true, true, true));
    moveSignal(SIGNAL_N2, BELOW(58.0F));
    CHECK((out.ownData.mode == MODE_ACCEL) && areCommands(true, true, true));
    goTo(MODE_RUN);
    CHECK(areCommands(true, false, false));
    goTo(MODE_ABORT);
    CHECK(areCommands(false, false, false));
}

static void TC_HLR_020(void)
{
    for (int32_t mode = 1; mode <= 6; mode++)
    {
        goTo((engineMode_t)mode);
        in.isMasterOn = false;
        step(1U);
        CHECK((out.ownData.mode == MODE_OFF) && areOff());
    }
}

static void TC_HLR_021(void)
{
    /* Each missing condition keeps the engine off */
    goTo(MODE_OFF);
    step(100U);
    CHECK(out.ownData.mode == MODE_OFF);
    goTo(MODE_OFF);
    in.crossData.health                          = HEALTH_DEGRADED; /* This channel stays in control */
    in.sensors[SIGNAL_ITT][SENSOR_OWN].isValid   = false;
    in.sensors[SIGNAL_ITT][SENSOR_CROSS].isValid = false;
    step(5U);
    in.isMasterOn = true;
    step(100U);
    CHECK((out.ownData.mode == MODE_OFF) && out.ownData.isInControl);
    goTo(MODE_OFF);
    in.crossData = (channelData_t){HEALTH_GOOD, MODE_OFF, 0.0F, true, false, ABORT_NONE};
    in.isCrossInControl   = true;
    in.isPlatformOk       = false;
    step(1U);
    in.isMasterOn = true;
    step(100U);
    CHECK((out.ownData.mode == MODE_OFF) && !out.ownData.isInControl);
    /* The engine is too hot or too fast. The start begins by itself when it is not any more */
    goTo(MODE_OFF);
    moveSignal(SIGNAL_ITT, ABOVE(250.0F));
    moveSignal(SIGNAL_N2, 50.0F);
    in.isMasterOn = true;
    step(100U);
    CHECK((out.ownData.mode == MODE_OFF) && out.ownData.isInControl);
    moveSignal(SIGNAL_N2, ABOVE(50.0F));
    moveSignal(SIGNAL_ITT, 250.0F);
    step(100U);
    CHECK(out.ownData.mode == MODE_OFF);
    moveSignal(SIGNAL_N2, 50.0F);
    CHECK(out.ownData.mode == MODE_TEST);
}

static void TC_HLR_022(void)
{
    /* CRANK ends at 20 % */
    goTo(MODE_CRANK);
    moveSignal(SIGNAL_N2, BELOW(20.0F));
    step(10U);
    CHECK(out.ownData.mode == MODE_CRANK);
    moveSignal(SIGNAL_N2, 20.0F);
    CHECK(out.ownData.mode == MODE_LIGHT);
    /* or after 20 s. goTo() has used the cycles of moveSignal() already, so the time starts anew here */
    goTo(MODE_TEST);
    step(50U);
    CHECK(out.ownData.mode == MODE_CRANK);
    step(1999U);
    CHECK(out.ownData.mode == MODE_CRANK);
    step(1U);
    CHECK(isAborted(ABORT_CRANK));
}

static void TC_HLR_023(void)
{
    /* ITT at fuel opening: 15 degC. The rise has to be 50 degC */
    goTo(MODE_LIGHT);
    moveSignal(SIGNAL_ITT, 64.9F);
    step(10U);
    CHECK(out.ownData.mode == MODE_LIGHT);
    moveSignal(SIGNAL_ITT, 65.0F);
    CHECK(out.ownData.mode == MODE_ACCEL);
    /* Warm engine: 300 degC when the fuel is opened */
    goTo(MODE_CRANK);
    moveSignal(SIGNAL_ITT, 300.0F);
    moveSignal(SIGNAL_N2, 20.0F);
    moveSignal(SIGNAL_ITT, 349.0F);
    CHECK(out.ownData.mode == MODE_LIGHT);
    moveSignal(SIGNAL_ITT, 350.0F);
    CHECK(out.ownData.mode == MODE_ACCEL);
    /* No light-off within 10 s */
    goTo(MODE_LIGHT);
    step(999U);
    CHECK(out.ownData.mode == MODE_LIGHT);
    step(1U);
    CHECK(isAborted(ABORT_LIGHT) && areOff());
}

static void TC_HLR_024(void)
{
    goTo(MODE_ACCEL);
    moveSignal(SIGNAL_N2, BELOW(58.0F));
    step(10U);
    CHECK(out.ownData.mode == MODE_ACCEL);
    moveSignal(SIGNAL_N2, 58.0F);
    CHECK(out.ownData.mode == MODE_RUN);
    /* Not within 60 s */
    goTo(MODE_LIGHT);
    moveSignal(SIGNAL_ITT, 65.0F);
    CHECK(out.ownData.mode == MODE_ACCEL);
    step(5999U);
    CHECK(out.ownData.mode == MODE_ACCEL);
    step(1U);
    CHECK(isAborted(ABORT_HUNG) && areOff());
}

static void TC_HLR_025(void)
{
    for (int32_t mode = 1; mode <= 4; mode++)
    {
        /* Too hot. In MODE_LIGHT the rise ends the mode before 600 degC, therefore the engine is warm there */
        goTo((engineMode_t)mode);
        if (mode == 3)
        {
            goTo(MODE_CRANK);
            moveSignal(SIGNAL_ITT, 590.0F);
            moveSignal(SIGNAL_N2, 20.0F);
            CHECK(out.ownData.mode == MODE_LIGHT);
        }
        moveSignal(SIGNAL_ITT, 600.0F);
        CHECK(out.ownData.mode == (engineMode_t)mode);
        moveSignal(SIGNAL_ITT, ABOVE(600.0F));
        CHECK(isAborted(ABORT_HOT) && areOff());
        /* Signal lost */
        goTo((engineMode_t)mode);
        in.sensors[SIGNAL_ITT][SENSOR_OWN].isValid   = false;
        in.sensors[SIGNAL_ITT][SENSOR_CROSS].isValid = false;
        step(4U);
        CHECK(out.ownData.mode == (engineMode_t)mode);
        step(1U);
        CHECK(isAborted(ABORT_HOT) && areOff());
    }
}

static void TC_HLR_026(void)
{
    goToCruise();
    moveSignal(SIGNAL_N2, 50.0F);
    step(10U);
    CHECK(out.ownData.mode == MODE_RUN);
    moveSignal(SIGNAL_N2, BELOW(50.0F));
    CHECK(isAborted(ABORT_FLAMEOUT) && areOff());
}

static void TC_HLR_027(void)
{
    static const engineMode_t modes[] = {MODE_CRANK, MODE_LIGHT, MODE_ACCEL, MODE_RUN};

    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        goTo(modes[i]);
        setSignal(SIGNAL_N1, 108.0F, 108.0F);
        step(3U);
        CHECK(isAborted(ABORT_OVERSPEED));
    }
}

static void TC_HLR_028(void)
{
    /* This channel fails and the other one, too */
    for (int32_t mode = 1; mode <= 5; mode++)
    {
        goTo((engineMode_t)mode);
        in.isPlatformOk     = false;
        in.crossData.health = HEALTH_FAILED;
        step(1U);
        CHECK(isAborted(ABORT_NO_CONTROL) && areOff());
        /* The fault disappears, the engine stays off */
        in.isPlatformOk = true;
        step(1000U);
        CHECK(isAborted(ABORT_NO_CONTROL) && areOff());
    }
}

static void TC_HLR_029(void)
{
    /* Abort, reason and the way back */
    goTo(MODE_ABORT);
    CHECK(out.ownData.abortReason == ABORT_FLAMEOUT);
    moveSignal(SIGNAL_N2, 0.0F);
    moveSignal(SIGNAL_ITT, 100.0F);
    step(6000U);
    CHECK(isAborted(ABORT_FLAMEOUT));
    in.isMasterOn = false;
    step(500U);
    CHECK((out.ownData.mode == MODE_OFF) && (out.ownData.abortReason == ABORT_FLAMEOUT));
    in.isMasterOn = true;
    step(1U);
    CHECK((out.ownData.mode == MODE_TEST) && (out.ownData.abortReason == ABORT_NONE));
}

static void TC_HLR_030(void)
{
    /* No fault of a single signal or input stops a running engine */
    for (uint32_t i = 0U; i < 9U; i++)
    {
        goToCruise();
        in.crossData.health = HEALTH_VALVE_FAULT; /* This channel stays in control */
        if (i < SIGNAL_COUNT)
        {
            in.sensors[i][SENSOR_OWN].isValid = false;
        }
        if ((i == SIGNAL_ITT) || (i == SIGNAL_PS3) || (i == SIGNAL_TLA))
        {
            in.sensors[i][SENSOR_CROSS].isValid = false;
        }
        in.isFuelValveOk    = (i != 5U);
        in.isCrossDataValid = (i != 6U);
        if (i == 7U)
        {
            moveSignal(SIGNAL_ITT, 1190.0F);
        }
        in.isOverspeedCoilOn = (i == 8U);
        for (uint32_t cycle = 0U; cycle < 1000U; cycle++)
        {
            eecAppStep(&app, &in, &out);
        }
        CHECK((out.ownData.mode == MODE_RUN) && out.isFuelValveOpen && out.ownData.isInControl);
    }
}

static void TC_HLR_031(void)
{
    /* The other channel sends a mode that does not exist, then it fails */
    goToCruise();
    in.sensors[SIGNAL_TLA][SENSOR_OWN].isValid = false;
    in.crossData        = (channelData_t){HEALTH_GOOD, (engineMode_t)9, 300.0F, true, true, ABORT_NONE};
    in.isCrossInControl = true;
    step(10U);
    CHECK(!out.ownData.isInControl);
    in.crossData.health      = HEALTH_FAILED;
    in.crossData.isInControl = false;
    in.isCrossInControl      = false;
    step(1U);
    CHECK(out.ownData.isInControl && isAborted(ABORT_BAD_MODE) && areOff());
}

static void TC_HLR_032(void)
{
    static const float32_t points[][2] = {{20.0F, 45.0F}, {30.0F, 55.0F}, {40.0F, 65.0F}, {49.0F, 80.0F}, {57.9F, 94.833F}};

    goTo(MODE_TEST);
    CHECK_NEAR(out.fuelFlow, 0.0F, 0.0F);
    goTo(MODE_CRANK);
    CHECK_NEAR(out.fuelFlow, 0.0F, 0.0F);
    goTo(MODE_LIGHT);
    CHECK_NEAR(out.fuelFlow, 40.0F, 0.0F);
    goTo(MODE_ACCEL);
    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        moveSignal(SIGNAL_N2, points[i][0]);
        CHECK_NEAR(out.fuelFlow, points[i][1], 0.01F);
    }
    /* Below the table */
    moveSignal(SIGNAL_N2, 15.0F);
    CHECK_NEAR(out.fuelFlow, 45.0F, 0.01F);
}

static void TC_HLR_033(void)
{
    /* N1 demand: at the demanded speed the fuel flow stays, 1 % below it rises and 1 % above it falls */
    static const float32_t points[][2] = {{0.0F, 28.0F}, {10.0F, 39.0F}, {20.0F, 50.0F}, {40.0F, 72.0F},
                                          {50.0F, 80.0F}, {60.0F, 88.0F}, {69.0F, 94.0F}, {78.0F, 100.0F}, {82.0F, 100.0F}};

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        goToCruise();
        /* Both together, so that the fuel flow stays away from its limits */
        for (uint32_t n = 1U; n <= 50U; n++)
        {
            const float32_t part = (float32_t)n / 50.0F;
            const float32_t tla  = 50.0F + ((points[i][0] - 50.0F) * part);
            const float32_t n1   = 80.0F + ((points[i][1] - 80.0F) * part);

            setSignal(SIGNAL_TLA, tla, tla);
            setSignal(SIGNAL_N1, n1, n1);
            step(1U);
        }
        step(1U);
        /* The PS3 range leaves room around the fuel flow */
        if (out.fuelFlow < 220.0F)
        {
            moveSignal(SIGNAL_PS3, 700.0F);
        }
        if (out.fuelFlow > 500.0F)
        {
            moveSignal(SIGNAL_PS3, 2400.0F);
            moveSignal(SIGNAL_N1, points[i][1] + 1.0F);
            step(100U);
            moveSignal(SIGNAL_N1, points[i][1]);
        }
        CHECK_NEAR(fuelChange(), 0.0F, 0.01F);
        moveSignal(SIGNAL_N1, points[i][1] - 1.0F);
        CHECK_NEAR(fuelChange(), 0.25F, 0.01F);
        moveSignal(SIGNAL_N1, points[i][1] + 1.0F);
        CHECK_NEAR(fuelChange(), -0.25F, 0.01F);
    }
}

static void TC_HLR_034(void)
{
    /* Largest and smallest fuel flow for PS3 */
    static const float32_t points[][2] = {{50.0F, 0.34F}, {60.0F, 0.37F}, {70.0F, 0.40F}, {90.0F, 0.40F}, {95.0F, 0.38F}, {100.0F, 0.36F}};

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        goToCruise();
        moveSignal(SIGNAL_TLA, 78.0F);
        moveSignal(SIGNAL_N2, points[i][0]);
        moveSignal(SIGNAL_PS3, 1000.0F);
        moveSignal(SIGNAL_N1, 40.0F);
        step(500U);
        CHECK_NEAR(out.fuelFlow, points[i][1] * 1000.0F, 0.01F);
        /* Below N2 = 56 % the idle floor raises the fuel flow (HLR-FUE-016) */
        moveSignal(SIGNAL_N2, fmaxf(points[i][0], 60.0F));
        moveSignal(SIGNAL_TLA, 0.0F);
        moveSignal(SIGNAL_N1, 60.0F);
        step(500U);
        CHECK_NEAR(out.fuelFlow, 100.0F, 0.01F);
    }
}

static void TC_HLR_035(void)
{
    /* 50 and 600 kg/h have priority over the limits that depend on PS3 */
    goToCruise();
    moveSignal(SIGNAL_TLA, 78.0F);
    moveSignal(SIGNAL_N1, 40.0F);
    moveSignal(SIGNAL_PS3, 2400.0F);
    step(500U);
    CHECK_NEAR(out.fuelFlow, 600.0F, 0.0F);
    moveSignal(SIGNAL_PS3, 100.0F);
    step(10U);
    CHECK_NEAR(out.fuelFlow, 50.0F, 0.0F);
    moveSignal(SIGNAL_TLA, 0.0F);
    step(500U);
    CHECK_NEAR(out.fuelFlow, 50.0F, 0.0F);
}

static void TC_HLR_036(void)
{
    /* 10 s at the ratio limit, then the demand falls just below N1 */
    float32_t last;

    goToCruise();
    moveSignal(SIGNAL_TLA, 78.0F);
    moveSignal(SIGNAL_N1, 50.0F);
    step(1000U);
    CHECK_NEAR(out.fuelFlow, 0.40F * 1400.0F, 0.01F);
    last = out.fuelFlow;
    for (float32_t tla = 70.0F; tla >= 20.0F; tla -= 10.0F)
    {
        setSignal(SIGNAL_TLA, tla, tla);
        step(1U);
        CHECK_NEAR(out.fuelFlow, last, 0.01F);
    }
    setSignal(SIGNAL_TLA, 19.0F, 19.0F);
    step(1U);
    CHECK(out.fuelFlow < (last - 0.2F));
}

static void TC_HLR_037(void)
{
    /* ITT lost: N1 demand not above 85 %, no ITT limit */
    goToCruise();
    in.crossData.health = HEALTH_DEGRADED; /* This channel stays in control */
    in.sensors[SIGNAL_ITT][SENSOR_OWN]   = (sample_t){1000.0F, false};
    in.sensors[SIGNAL_ITT][SENSOR_CROSS] = (sample_t){1000.0F, false};
    step(5U);
    moveSignal(SIGNAL_TLA, 78.0F);
    moveSignal(SIGNAL_N1, 84.0F);
    CHECK_NEAR(fuelChange(), 0.25F, 0.01F);
    moveSignal(SIGNAL_N1, 86.0F);
    CHECK_NEAR(fuelChange(), -0.25F, 0.01F);
    /* A smaller demand counts as usual */
    moveSignal(SIGNAL_TLA, 50.0F);
    moveSignal(SIGNAL_N1, 79.0F);
    CHECK_NEAR(fuelChange(), 0.25F, 0.01F);
}

static void TC_HLR_038(void)
{
    /* PS3 lost: the fuel flow rises by 1 kg/h per cycle at most. First both sensors fail, then they disagree */
    for (uint32_t i = 0U; i < 2U; i++)
    {
        goToCruise();
        in.crossData.health = HEALTH_DEGRADED; /* This channel stays in control */
        moveSignal(SIGNAL_PS3, 1000.0F);
        if (i == 0U)
        {
            in.sensors[SIGNAL_PS3][SENSOR_OWN].isValid   = false;
            in.sensors[SIGNAL_PS3][SENSOR_CROSS].isValid = false;
        }
        else
        {
            in.sensors[SIGNAL_PS3][SENSOR_CROSS].value = 1051.0F;
        }
        step(5U);
        CHECK((out.faults & BIT_LOST(SIGNAL_PS3)) != 0U);
        moveSignal(SIGNAL_TLA, 78.0F);
        CHECK_NEAR(fuelChange(), 1.0F, 0.01F);
        /* The largest ratio with 1000 kPa would be 400 kg/h */
        step(100U);
        CHECK(out.fuelFlow > 401.0F);
        /* A smaller step is not affected, N1 = 99 % is 1 % below the demand */
        moveSignal(SIGNAL_N1, 99.0F);
        CHECK_NEAR(fuelChange(), 0.25F, 0.01F);
        moveSignal(SIGNAL_TLA, 60.0F);
        CHECK_NEAR(fuelChange(), -2.75F, 0.01F);
    }
}

static void TC_HLR_039(void)
{
    /* Lever lost: idle */
    goToCruise();
    in.crossData.health = HEALTH_DEGRADED; /* This channel stays in control */
    in.sensors[SIGNAL_TLA][SENSOR_OWN].isValid   = false;
    in.sensors[SIGNAL_TLA][SENSOR_CROSS].isValid = false;
    step(5U);
    moveSignal(SIGNAL_PS3, 500.0F);
    moveSignal(SIGNAL_N1, 29.0F);
    CHECK_NEAR(fuelChange(), -0.25F, 0.01F);
    step(200U); /* Away from the ratio limit */
    moveSignal(SIGNAL_N1, 27.0F);
    CHECK_NEAR(fuelChange(), 0.25F, 0.01F);
}

static void TC_HLR_040(void)
{
    /* Health of the channel for every sensor and for the other faults */
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        goToCruise();
        CHECK(out.ownData.health == HEALTH_GOOD);
        in.sensors[s][SENSOR_CROSS].isValid = false;
        step(5U);
        CHECK(out.ownData.health == HEALTH_GOOD);
        in.sensors[s][SENSOR_OWN].isValid = false;
        step(5U);
        CHECK(out.ownData.health == ((s <= SIGNAL_N2) ? HEALTH_FAILED : HEALTH_DEGRADED));
        goToCruise();
        in.sensors[s][SENSOR_OWN].isValid = false;
        step(5U);
        CHECK(out.ownData.health == HEALTH_DEGRADED);
    }
    goToCruise();
    in.sensors[SIGNAL_TLA][SENSOR_OWN].isValid = false;
    step(5U);
    CHECK(out.ownData.health == HEALTH_DEGRADED);
    in.isFuelValveOk = false;
    step(1U);
    CHECK(out.ownData.health == HEALTH_VALVE_FAULT);
    in.isPlatformOk = false;
    step(1U);
    CHECK(out.ownData.health == HEALTH_FAILED);
    goToCruise();
    in.isCrossDataValid = false;
    step(1U);
    CHECK(out.ownData.health == HEALTH_GOOD);
}

static void TC_HLR_041(void)
{
    /* Fuel valve fault: kept until MODE_OFF, although it is reported for one cycle only */
    goToCruise();
    in.isFuelValveOk = false;
    step(1U);
    in.isFuelValveOk = true;
    step(1000U);
    CHECK((out.faults == BIT(23U)) && (out.ownData.health == HEALTH_VALVE_FAULT));
    in.isMasterOn = false;
    step(2U);
    CHECK(out.faults == 0U);
}

static void TC_HLR_042(void)
{
    /* Standby channel: takes over mode and fuel flow, gives no commands. Data without a number or range are harmless */
    goToCruise();
    in.crossData        = (channelData_t){HEALTH_GOOD, MODE_ACCEL, 77.0F, true, true, ABORT_NONE};
    in.isCrossInControl = true;
    in.sensors[SIGNAL_TLA][SENSOR_OWN].isValid = false;
    step(10U);
    CHECK((out.ownData.mode == MODE_ACCEL) && !out.ownData.isInControl && areOff());
    CHECK_NEAR(out.ownData.fuelFlow, 77.0F, 0.0F);
    in.crossData.fuelFlow = NAN;
    step(1U);
    CHECK_NEAR(out.ownData.fuelFlow, 0.0F, 0.0F);
    in.crossData.fuelFlow = 1000.0F;
    step(1U);
    CHECK_NEAR(out.ownData.fuelFlow, 600.0F, 0.0F);
    /* CCDL lost: own mode and the last fuel flow */
    in.crossData.fuelFlow = 88.0F;
    step(1U);
    in.isCrossDataValid   = false;
    in.crossData.mode     = MODE_OFF;
    in.crossData.fuelFlow = 0.0F;
    step(10U);
    CHECK((out.ownData.mode == MODE_RUN) && !out.ownData.isInControl && areOff());
    CHECK_NEAR(out.ownData.fuelFlow, 88.0F, 0.0F);
}

static void TC_HLR_043(void)
{
    /* Data for the other channel */
    goToCruise();
    CHECK((out.ownData.mode == MODE_RUN) && (out.ownData.health == HEALTH_GOOD) && out.ownData.isInControl);
    CHECK_NEAR(out.ownData.fuelFlow, out.fuelFlow, 0.0F);
    CHECK(out.ownData.isReceiving);
    in.isCrossDataValid = false;
    step(1U);
    CHECK(!out.ownData.isReceiving && (out.faults == BIT(21U)));
}

static void TC_HLR_044(void)
{
    /* Fault word: platform, missing protection test after a restart in flight, unused bits */
    goToCruise();
    CHECK(out.faults == 0U);
    in.isPlatformOk = false;
    step(1U);
    CHECK(out.faults == BIT(22U));
    in.isPlatformOk = true;
    in.crossData    = (channelData_t){HEALTH_GOOD, MODE_RUN, 300.0F, true, true, ABORT_NONE};
    eecAppInit(&app, true);
    step(105U);
    CHECK((out.ownData.mode == MODE_RUN) && (out.faults == BIT(20U)));
    in.isPlatformOk     = false;
    in.isFuelValveOk    = false;
    in.isCrossDataValid = false;
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        in.sensors[s][SENSOR_OWN].isValid   = false;
        in.sensors[s][SENSOR_CROSS].isValid = false;
    }
    step(5U);
    CHECK(out.faults == 0x00F07FFFU);
}

/* Decision which channel is in control. Both channels run together, their health and the CCDL reception change at random. All
 * transitions are checked by test/analysis/channel_states.c, here the complete software shows the same limits */
typedef struct
{
    eecApp_t      apps[2];
    channelData_t data[2];
} pair_t;

static bool isActive(const pair_t *pair, uint32_t channel)
{
    return pair->data[channel].isInControl;
}

/* One cycle of both channels. input: health of A (0 HEALTH_GOOD, 1 HEALTH_VALVE_FAULT, 2 HEALTH_FAILED), health of B, reception of A,
 * reception of B. HEALTH_DEGRADED needs a faulty sensor, which stays faulty, so it cannot change in every cycle */
static void stepPair(pair_t *pair, uint32_t input)
{
    const uint32_t health[2]      = {input % 3U, (input / 3U) % 3U};
    const bool     isReceiving[2] = {((input / 9U) % 2U) != 0U, ((input / 18U) % 2U) != 0U};
    channelData_t  data[2];

    for (uint32_t c = 0U; c < 2U; c++)
    {
        /* In MODE_OFF neither of the two faults is stored */
        in.isFuelValveOk    = (health[c] != 1U);
        in.isPlatformOk     = (health[c] != 2U);
        in.isCrossDataValid = isReceiving[c];
        in.crossData        = pair->data[1U - c];
        in.isCrossInControl = pair->data[1U - c].isInControl;
        eecAppStep(&pair->apps[c], &in, &out);
        data[c] = out.ownData;
    }
    pair->data[0] = data[0];
    pair->data[1] = data[1];
}

/* Number of the health in stepPair() */
static uint32_t healthNumber(channelHealth_t health)
{
    return (health == HEALTH_GOOD) ? 0U : ((health == HEALTH_VALVE_FAULT) ? 1U : 2U);
}

static void TC_HLR_045(void)
{
    static pair_t pair;
    static bool   isSeen[144];
    uint32_t      random     = 1U;
    uint32_t      input      = 0U;
    uint32_t      bothRun    = 0U;
    uint32_t      bothRunMax = 0U;
    uint32_t      noneRun[2] = {0U, 0U};
    uint32_t      noneRunMax = 0U;
    uint32_t      stateCount = 0U;
    bool          isExclusive = true;
    bool          isFailedOff = true;

    powerUp();
    memset(isSeen, 0, sizeof(isSeen));
    eecAppInit(&pair.apps[0], true);
    eecAppInit(&pair.apps[1], false);
    memset(&pair.data, 0, sizeof(pair.data));
    pair.data[0].health = HEALTH_FAILED;
    pair.data[1].health = HEALTH_FAILED;
    for (uint32_t i = 0U; i < 60000U; i++)
    {
        const bool wasReceiving = pair.data[0].isReceiving && pair.data[1].isReceiving;
        bool       isBoth;
        uint32_t   state;

        /* The sensors need 1 s after the power-up. Later the inputs change at random in about every second cycle */
        random = (random * 1103515245U) + 12345U;
        if ((i > 100U) && (((random >> 16U) & 1U) != 0U))
        {
            input = (random >> 17U) % 36U;
        }
        stepPair(&pair, input);
        isBoth = isActive(&pair, 0U) && isActive(&pair, 1U);
        if (isBoth && wasReceiving && pair.data[0].isReceiving && pair.data[1].isReceiving)
        {
            isExclusive = false;
        }
        bothRun    = isBoth ? (bothRun + 1U) : 0U;
        bothRunMax = (bothRun > bothRunMax) ? bothRun : bothRunMax;
        for (uint32_t c = 0U; c < 2U; c++)
        {
            const bool isFailed = (pair.data[c].health == HEALTH_FAILED);

            /* Cycles without a channel in control while channel c is healthy all the time */
            noneRun[c] = (!isFailed && !isActive(&pair, 0U) && !isActive(&pair, 1U)) ? (noneRun[c] + 1U) : 0U;
            noneRunMax = (noneRun[c] > noneRunMax) ? noneRun[c] : noneRunMax;
            isFailedOff = isFailedOff && !(isFailed && isActive(&pair, c));
        }
        state = healthNumber(pair.data[0].health) + (3U * healthNumber(pair.data[1].health)) + (isActive(&pair, 0U) ? 9U : 0U)
                + (isActive(&pair, 1U) ? 18U : 0U) + (pair.data[0].isReceiving ? 36U : 0U) + (pair.data[1].isReceiving ? 72U : 0U);
        stateCount += isSeen[state] ? 0U : 1U;
        isSeen[state] = true;
    }
    CHECK(isExclusive);
    CHECK(isFailedOff);
    CHECK(bothRunMax <= 3U);
    CHECK(noneRunMax <= 2U);
    /* 96 states can be reached without HEALTH_DEGRADED, the random walk has to visit all of them. test/analysis/channel_states.c
     * checks all states with all four values of the health */
    CHECK(stateCount == 96U);
}

static void TC_HLR_046(void)
{
    /* Same health: the channel in control stays, and a restarted channel does not take over */
    goToCruise();
    in.crossData = (channelData_t){HEALTH_GOOD, MODE_RUN, 300.0F, false, true, ABORT_NONE};
    step(100U);
    CHECK(out.ownData.isInControl);
    in.crossData.isInControl = true;
    in.isCrossInControl      = true;
    eecAppInit(&app, true);
    step(500U);
    CHECK(!out.ownData.isInControl && (out.ownData.mode == MODE_RUN));
    /* The other channel gets worse, then better than this channel */
    in.crossData.health = HEALTH_DEGRADED;
    step(1U);
    CHECK(out.ownData.isInControl);
    in.crossData.health = HEALTH_GOOD;
    in.crossData.isInControl = false;
    in.isFuelValveOk    = false;
    step(1U);
    CHECK(out.ownData.isInControl);
    step(1U);
    CHECK(!out.ownData.isInControl);
}

static void TC_HLR_047(void)
{
    /* Without CCDL. Channel B gives way to the wired discrete, channel A does not */
    for (uint32_t i = 0U; i < 2U; i++)
    {
        const bool isChannelA = (i == 0U);

        powerUp();
        in.isCrossDataValid = false;
        in.isCrossInControl = true;
        eecAppInit(&app, isChannelA);
        step(200U);
        CHECK(!out.ownData.isInControl);
        in.isCrossInControl = false;
        step(1U);
        CHECK(out.ownData.isInControl);
        in.isCrossInControl = true;
        step(1U);
        CHECK(out.ownData.isInControl == isChannelA);
    }
    /* The CCDL works: a wired discrete that is stuck has no effect */
    powerUp();
    in.isCrossInControl = true;
    step(101U);
    CHECK(out.ownData.isInControl);
    powerUp();
    in.crossData.health = HEALTH_FAILED;
    eecAppInit(&app, false);
    step(101U);
    CHECK(out.ownData.isInControl);
    in.crossData.health = HEALTH_GOOD;
    in.isCrossInControl = true;
    step(10U);
    CHECK(out.ownData.isInControl);
    in.crossData.isInControl = true;
    in.isCrossInControl      = false;
    step(1U);
    CHECK(!out.ownData.isInControl);
}

static void TC_HLR_048(void)
{
    /* Change of the channel after 9 s in MODE_LIGHT: the 10 s start again */
    goTo(MODE_LIGHT);
    in.crossData = (channelData_t){HEALTH_GOOD, MODE_LIGHT, 40.0F, true, true, ABORT_NONE};
    in.isCrossInControl = true;
    in.isFuelValveOk    = false;
    step(900U);
    CHECK(!out.ownData.isInControl && (out.ownData.mode == MODE_LIGHT));
    in.crossData.health      = HEALTH_FAILED;
    in.crossData.isInControl = false;
    in.isCrossInControl      = false;
    step(1U);
    CHECK(out.ownData.isInControl && out.isFuelValveOpen);
    CHECK_NEAR(out.fuelFlow, 40.0F, 0.0F);
    step(998U);
    CHECK(out.ownData.mode == MODE_LIGHT);
    step(1U);
    CHECK(isAborted(ABORT_LIGHT));
}

static void TC_HLR_049(void)
{
    /* Idle floor. The other signals ask for less fuel: N1 too high, then N2 too high, then ITT too high */
    static const float32_t points[][5] = {/* N1, N2, ITT, TLA, change */
                                          {80.0F, 55.0F, 600.0F, 0.0F, 1.0F},    {80.0F, 57.0F, 600.0F, 0.0F, -1.0F},
                                          {24.0F, 105.0F, 600.0F, 40.0F, 0.25F}, {26.0F, 105.0F, 600.0F, 40.0F, -0.25F},
                                          {24.0F, 90.0F, 1100.0F, 40.0F, 0.25F}, {26.0F, 90.0F, 1100.0F, 40.0F, -0.25F}};

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        goToCruise();
        moveSignal(SIGNAL_PS3, 1500.0F);
        moveSignal(SIGNAL_TLA, points[i][3]);
        moveSignal(SIGNAL_ITT, points[i][2]);
        /* Just above the floor the fuel flow falls slowly to the middle of its range */
        moveSignal(SIGNAL_N1, (points[i][0] < 30.0F) ? 30.0F : points[i][0]);
        moveSignal(SIGNAL_N2, (points[i][1] < 60.0F) ? 60.0F : points[i][1]);
        for (uint32_t n = 0U; (n < 1000U) && (out.fuelFlow > 350.0F); n++)
        {
            step(1U);
        }
        moveSignal(SIGNAL_N1, points[i][0]);
        moveSignal(SIGNAL_N2, points[i][1]);
        CHECK_NEAR(fuelChange(), points[i][4], 0.01F);
        CHECK(out.ownData.mode == MODE_RUN);
    }
}

static void TC_HLR_050(void)
{
    /* Warm engine, 300 degC when the fuel is opened. This channel takes over in MODE_LIGHT and needs the same rise of 50 degC */
    powerUp();
    in.crossData.isInControl = true;
    in.isCrossInControl      = true;
    step(101U);
    in.isMasterOn     = true;
    in.crossData.mode = MODE_TEST;
    step(50U);
    in.crossData.mode = MODE_CRANK;
    moveSignal(SIGNAL_ITT, 300.0F);
    moveSignal(SIGNAL_N2, 20.0F);
    in.crossData.mode     = MODE_LIGHT;
    in.crossData.fuelFlow = 40.0F;
    moveSignal(SIGNAL_ITT, 340.0F);
    CHECK(!out.ownData.isInControl && (out.ownData.mode == MODE_LIGHT));
    in.crossData.health      = HEALTH_FAILED;
    in.crossData.isInControl = false;
    in.isCrossInControl      = false;
    step(5U);
    CHECK(out.ownData.isInControl && (out.ownData.mode == MODE_LIGHT));
    moveSignal(SIGNAL_ITT, 349.0F);
    CHECK(out.ownData.mode == MODE_LIGHT);
    moveSignal(SIGNAL_ITT, 350.0F);
    CHECK(out.ownData.mode == MODE_ACCEL);
}

static void TC_HLR_051(void)
{
    /* Standby channel: the abort reason belongs to the mode that it takes over */
    goToCruise();
    in.crossData        = (channelData_t){HEALTH_GOOD, MODE_ABORT, 0.0F, true, true, ABORT_OVERSPEED};
    in.isCrossInControl = true;
    in.sensors[SIGNAL_TLA][SENSOR_OWN].isValid = false;
    step(10U);
    CHECK(!out.ownData.isInControl && isAborted(ABORT_OVERSPEED));
    /* It gets the control: the reason stays */
    in.crossData.health      = HEALTH_FAILED;
    in.crossData.isInControl = false;
    in.isCrossInControl      = false;
    step(1U);
    CHECK(out.ownData.isInControl && isAborted(ABORT_OVERSPEED) && areOff());
    in.isMasterOn = false;
    step(1U);
    CHECK((out.ownData.mode == MODE_OFF) && (out.ownData.abortReason == ABORT_OVERSPEED));
    /* The other channel does the next start: the old reason is not reported any more */
    in.crossData        = (channelData_t){HEALTH_GOOD, MODE_TEST, 0.0F, true, true, ABORT_NONE};
    in.isCrossInControl = true;
    in.isMasterOn       = true;
    step(1U);
    CHECK(!out.ownData.isInControl && (out.ownData.mode == MODE_TEST) && (out.ownData.abortReason == ABORT_NONE));
}

static void TC_HLR_052(void)
{
    /* A faulty cycle during the recovery extends it by 20 cycles, but the rest is never longer than 100 cycles */
    static const uint32_t cycles[][2] = {{60U, 60U}, {10U, 100U}, {99U, 21U}}; /* Good cycles before, needed good cycles after */

    for (uint32_t i = 0U; i < COUNT_OF(cycles); i++)
    {
        powerUp();
        step(cycles[i][0]);
        in.sensors[SIGNAL_N1][SENSOR_OWN].isValid = false;
        step(1U);
        in.sensors[SIGNAL_N1][SENSOR_OWN].isValid = true;
        step(cycles[i][1] - 1U);
        CHECK((out.faults & BIT(0U)) != 0U);
        step(1U);
        CHECK((out.faults & BIT(0U)) == 0U);
    }
    /* The same for the disagreement of the sensors */
    goToCruise();
    in.sensors[SIGNAL_TLA][SENSOR_OWN].value = 53.5F;
    step(5U);
    in.sensors[SIGNAL_TLA][SENSOR_OWN].value = 50.0F;
    step(50U);
    in.sensors[SIGNAL_TLA][SENSOR_OWN].value = 53.5F;
    step(1U);
    in.sensors[SIGNAL_TLA][SENSOR_OWN].value = 50.0F;
    step(69U);
    CHECK((out.faults & BIT_DIFFERENT(SIGNAL_TLA)) != 0U);
    step(1U);
    CHECK((out.faults & BIT_DIFFERENT(SIGNAL_TLA)) == 0U);
}

static void TC_HLR_053(void)
{
    /* The other channel does the start. The coil of this channel has no current: only a report, the start goes on */
    powerUp();
    in.crossData        = (channelData_t){HEALTH_GOOD, MODE_OFF, 0.0F, true, true, ABORT_NONE};
    in.isCrossInControl = true;
    step(101U);
    in.isMasterOn     = true;
    in.crossData.mode = MODE_TEST;
    for (uint32_t i = 0U; i < 50U; i++)
    {
        eecAppStep(&app, &in, &out);
    }
    CHECK(out.isOverspeedCoilOn && !in.isOverspeedCoilOn && (out.faults == 0U));
    in.crossData.mode = MODE_CRANK;
    eecAppStep(&app, &in, &out); /* The protection still sees MODE_TEST */
    eecAppStep(&app, &in, &out);
    CHECK((out.ownData.mode == MODE_CRANK) && !out.ownData.isInControl && (out.ownData.health == HEALTH_GOOD));
    CHECK((out.faults == BIT(20U)) && (out.ownData.abortReason == ABORT_NONE));
}

void testHlr(void)
{
    static const testCase_t cases[] = {
        CASE(TC_HLR_001), CASE(TC_HLR_002), CASE(TC_HLR_003), CASE(TC_HLR_004), CASE(TC_HLR_005), CASE(TC_HLR_006), CASE(TC_HLR_007),
        CASE(TC_HLR_008), CASE(TC_HLR_009), CASE(TC_HLR_010), CASE(TC_HLR_011), CASE(TC_HLR_012), CASE(TC_HLR_013), CASE(TC_HLR_014),
        CASE(TC_HLR_015), CASE(TC_HLR_016), CASE(TC_HLR_017), CASE(TC_HLR_018), CASE(TC_HLR_019), CASE(TC_HLR_020), CASE(TC_HLR_021),
        CASE(TC_HLR_022), CASE(TC_HLR_023), CASE(TC_HLR_024), CASE(TC_HLR_025), CASE(TC_HLR_026), CASE(TC_HLR_027), CASE(TC_HLR_028),
        CASE(TC_HLR_029), CASE(TC_HLR_030), CASE(TC_HLR_031), CASE(TC_HLR_032), CASE(TC_HLR_033), CASE(TC_HLR_034), CASE(TC_HLR_035),
        CASE(TC_HLR_036), CASE(TC_HLR_037), CASE(TC_HLR_038), CASE(TC_HLR_039), CASE(TC_HLR_040), CASE(TC_HLR_041), CASE(TC_HLR_042),
        CASE(TC_HLR_043), CASE(TC_HLR_044), CASE(TC_HLR_045), CASE(TC_HLR_046), CASE(TC_HLR_047), CASE(TC_HLR_048),
        CASE(TC_HLR_049), CASE(TC_HLR_050), CASE(TC_HLR_051), CASE(TC_HLR_052), CASE(TC_HLR_053)};

    testRun(cases, COUNT_OF(cases));
}
