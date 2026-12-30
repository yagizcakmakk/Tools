/**
 * @file  test_signal.c
 * @brief Low-level tests of signal_select.c
 */
#include "signal_select.h"
#include "test.h"

/* Table S-1 of the SRD, typed in again on purpose */
static const struct
{
    float32_t min;
    float32_t max;
    float32_t step;
    float32_t tolerance;
    float32_t nominal; /* A normal value with room for steps and differences */
    bool      isHigh;
} limits[SIGNAL_COUNT] = {{0.0F, 130.0F, 3.0F, 3.0F, 64.0F, true},
                          {0.0F, 130.0F, 3.0F, 3.0F, 80.0F, true},
                          {-60.0F, 1200.0F, 20.0F, 40.0F, 640.0F, true},
                          {10.0F, 2500.0F, 100.0F, 50.0F, 1024.0F, false},
                          {-2.0F, 82.0F, 10.0F, 3.0F, 32.0F, false}};

static signalState_t states[SIGNAL_COUNT];
static sample_t      sensors[SIGNAL_COUNT][SENSOR_COUNT];
static sample_t      signals[SIGNAL_COUNT];

static void run(uint32_t cycles, bool isEngineOff)
{
    for (uint32_t i = 0U; i < cycles; i++)
    {
        signalUpdate(states, (const sample_t(*)[SENSOR_COUNT])sensors, isEngineOff, signals);
    }
}

static void setSample(uint32_t signal, float32_t own, float32_t cross)
{
    sensors[signal][SENSOR_OWN].value   = own;
    sensors[signal][SENSOR_CROSS].value = cross;
}

static void setValid(uint32_t signal, bool isOwnValid, bool isCrossValid)
{
    sensors[signal][SENSOR_OWN].isValid   = isOwnValid;
    sensors[signal][SENSOR_CROSS].isValid = isCrossValid;
}

/* All sensors healthy, engine on */
static void begin(void)
{
    signalInit(states);
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        setSample(s, limits[s].nominal, limits[s].nominal);
        setValid(s, true, true);
    }
    run(100U, true);
}

static bool isFaulty(uint32_t signal, uint32_t sensor)
{
    return states[signal].sensors[sensor].fault.isConfirmed;
}

static void TC_SIGNAL_001(void)
{
    /* Two contents of the memory before the call, so that every missing assignment is seen */
    for (int pattern = 0; pattern < 2; pattern++)
    {
        memset(states, pattern, sizeof(states));
        signalInit(states);
        for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
        {
            for (uint32_t i = 0U; i < SENSOR_COUNT; i++)
            {
                CHECK((states[s].sensors[i].fault.count == 100U) && isFaulty(s, i));
                CHECK_NEAR(states[s].sensors[i].lastSample, 0.0F, 0.0F);
            }
            CHECK((states[s].disagreement.count == 0U) && !states[s].disagreement.isConfirmed);
            CHECK_NEAR(states[s].value, 0.0F, 0.0F);
        }
    }
}

static void TC_SIGNAL_002(void)
{
    begin();
    signalInit(states);
    run(99U, true);
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        CHECK(!signals[s].isValid);
        CHECK_NEAR(signals[s].value, 0.0F, 0.0F);
    }
    run(1U, true);
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        CHECK(signals[s].isValid);
        CHECK_NEAR(signals[s].value, limits[s].nominal, 0.0F);
    }
}

static void TC_SIGNAL_003(void)
{
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        begin();
        setSample(s, limits[s].min, limits[s].min);
        run(1U, true);
        CHECK_NEAR(signals[s].value, limits[s].min, 0.0F);
        setSample(s, limits[s].max, limits[s].max);
        run(1U, true);
        CHECK_NEAR(signals[s].value, limits[s].max, 0.0F);
        setSample(s, BELOW(limits[s].min), BELOW(limits[s].min));
        run(1U, true);
        CHECK_NEAR(signals[s].value, limits[s].max, 0.0F);
        setSample(s, ABOVE(limits[s].max), ABOVE(limits[s].max));
        run(4U, true);
        CHECK(!signals[s].isValid);
    }
}

static void TC_SIGNAL_004(void)
{
    static const sample_t badSamples[4] = {{64.0F, false}, {NAN, true}, {INFINITY, true}, {-INFINITY, true}};

    for (uint32_t i = 0U; i < 4U; i++)
    {
        begin();
        sensors[SIGNAL_N1][SENSOR_OWN] = badSamples[i];
        run(4U, false);
        CHECK(!isFaulty(SIGNAL_N1, SENSOR_OWN));
        run(1U, false);
        CHECK(isFaulty(SIGNAL_N1, SENSOR_OWN) && !isFaulty(SIGNAL_N1, SENSOR_CROSS));
        CHECK(signals[SIGNAL_N1].isValid);
        CHECK_NEAR(signals[SIGNAL_N1].value, 64.0F, 0.0F);
    }
}

static void TC_SIGNAL_005(void)
{
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        const float32_t start = limits[s].nominal;
        const float32_t step  = limits[s].step;

        begin();
        setSample(s, start + step, start + step);
        run(1U, false);
        CHECK_NEAR(signals[s].value, start + step, 0.0F);
        setSample(s, start, start);
        run(1U, false);
        CHECK_NEAR(signals[s].value, start, 0.0F);
        setSample(s, start + step + 0.01F, start + step + 0.01F);
        run(1U, false);
        CHECK_NEAR(signals[s].value, start, 0.0F);
        setSample(s, start - step - 0.01F, start - step - 0.01F);
        run(1U, false);
        CHECK_NEAR(signals[s].value, start, 0.0F);
        /* A rejected sample is not the reference of the next one */
        setSample(s, start - (2.0F * step), start - (2.0F * step));
        run(1U, false);
        CHECK_NEAR(signals[s].value, start, 0.0F);
        setSample(s, start - step, start - step);
        run(1U, false);
        CHECK_NEAR(signals[s].value, start - step, 0.0F);
    }
}

static void TC_SIGNAL_006(void)
{
    begin();
    /* N1 uses the higher sensor. The own sensor is the higher one and fails */
    setSample(SIGNAL_N1, 66.0F, 64.0F);
    run(1U, false);
    CHECK_NEAR(signals[SIGNAL_N1].value, 66.0F, 0.0F);
    setValid(SIGNAL_N1, false, true);
    for (uint32_t i = 1U; i <= 10U; i++)
    {
        run(1U, false);
        CHECK(isFaulty(SIGNAL_N1, SENSOR_OWN) == (i >= 5U));
        CHECK_NEAR(signals[SIGNAL_N1].value, 64.0F, 0.0F);
        CHECK(signals[SIGNAL_N1].isValid);
    }
}

static void TC_SIGNAL_007(void)
{
    for (uint32_t sensor = 0U; sensor < SENSOR_COUNT; sensor++)
    {
        begin();
        sensors[SIGNAL_N1][sensor].isValid = false;
        run(5U, false);
        sensors[SIGNAL_N1][sensor].isValid = true;
        run(300U, false);
        CHECK(isFaulty(SIGNAL_N1, sensor));
        /* The good sensor falls, the stuck sensor stays and must not be used although it is higher */
        for (float32_t n1 = 63.0F; n1 >= 30.0F; n1 -= 1.0F)
        {
            sensors[SIGNAL_N1][1U - sensor].value = n1;
            run(1U, false);
            CHECK_NEAR(signals[SIGNAL_N1].value, n1, 0.0F);
        }
        CHECK(!states[SIGNAL_N1].disagreement.isConfirmed);
    }
}

static void TC_SIGNAL_008(void)
{
    begin();
    setValid(SIGNAL_N1, false, true);
    run(5U, false);
    setValid(SIGNAL_N1, true, true);
    setSample(SIGNAL_N1, 2.0F, 0.5F);
    run(99U, true);
    CHECK(isFaulty(SIGNAL_N1, SENSOR_OWN));
    CHECK_NEAR(signals[SIGNAL_N1].value, 0.5F, 0.0F);
    run(1U, true);
    CHECK(!isFaulty(SIGNAL_N1, SENSOR_OWN));
    CHECK_NEAR(signals[SIGNAL_N1].value, 2.0F, 0.0F);
}

/* Both sensors of all signals are faulty, the engine is on */
static void beginLost(void)
{
    begin();
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        setValid(s, false, false);
    }
    run(5U, false);
}

static void TC_SIGNAL_009(void)
{
    beginLost();
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        CHECK(!signals[s].isValid);
        setValid(s, true, true);
        /* Far from the last value, the difference is just the tolerance */
        setSample(s, limits[s].nominal / 2.0F, (limits[s].nominal / 2.0F) + limits[s].tolerance);
    }
    run(99U, false);
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        CHECK(!signals[s].isValid);
        CHECK_NEAR(signals[s].value, limits[s].nominal, 0.0F);
    }
    run(1U, false);
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        CHECK(signals[s].isValid && !isFaulty(s, SENSOR_OWN) && !isFaulty(s, SENSOR_CROSS));
        CHECK_NEAR(signals[s].value, (limits[s].nominal / 2.0F) + (limits[s].isHigh ? limits[s].tolerance : 0.0F), 0.0F);
    }
}

static void TC_SIGNAL_010(void)
{
    /* The difference is above the tolerance */
    beginLost();
    setValid(SIGNAL_N1, true, true);
    setSample(SIGNAL_N1, 64.0F, 67.01F);
    run(300U, false);
    CHECK(!signals[SIGNAL_N1].isValid);
    setSample(SIGNAL_N1, 67.01F, 64.0F);
    run(300U, false);
    CHECK(!signals[SIGNAL_N1].isValid);

    /* One of the samples is not plausible, the values match */
    setSample(SIGNAL_N1, 64.0F, 64.0F);
    setValid(SIGNAL_N1, false, true);
    run(300U, false);
    CHECK(isFaulty(SIGNAL_N1, SENSOR_OWN) && isFaulty(SIGNAL_N1, SENSOR_CROSS));
    setValid(SIGNAL_N1, true, false);
    run(300U, false);
    CHECK(isFaulty(SIGNAL_N1, SENSOR_OWN) && isFaulty(SIGNAL_N1, SENSOR_CROSS));

    /* An interruption after 99 good cycles starts the second again */
    setValid(SIGNAL_N1, true, true);
    run(99U, false);
    setSample(SIGNAL_N1, 64.0F, 68.0F);
    run(1U, false);
    setSample(SIGNAL_N1, 64.0F, 64.0F);
    run(20U, false);
    CHECK(!signals[SIGNAL_N1].isValid);
}

static void TC_SIGNAL_011(void)
{
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        const float32_t low  = limits[s].nominal;
        const float32_t high = limits[s].nominal + 2.0F;

        begin();
        setSample(s, low, high);
        run(1U, false);
        CHECK_NEAR(signals[s].value, limits[s].isHigh ? high : low, 0.0F);
        setSample(s, high, low);
        run(1U, false);
        CHECK_NEAR(signals[s].value, limits[s].isHigh ? high : low, 0.0F);
        setSample(s, low, low);
        run(1U, false);
        CHECK_NEAR(signals[s].value, low, 0.0F);
    }
}

static void TC_SIGNAL_012(void)
{
    /* The usable sensor would lose the selection if the other one were usable */
    begin();
    setSample(SIGNAL_N1, 65.0F, 66.0F);
    setSample(SIGNAL_TLA, 33.0F, 32.0F);
    setValid(SIGNAL_N1, true, false);
    setValid(SIGNAL_TLA, true, false);
    run(1U, false);
    CHECK_NEAR(signals[SIGNAL_N1].value, 65.0F, 0.0F);
    CHECK_NEAR(signals[SIGNAL_TLA].value, 33.0F, 0.0F);
    setSample(SIGNAL_N1, 66.0F, 65.0F);
    setSample(SIGNAL_TLA, 32.0F, 33.0F);
    setValid(SIGNAL_N1, false, true);
    setValid(SIGNAL_TLA, false, true);
    run(1U, false);
    CHECK_NEAR(signals[SIGNAL_N1].value, 65.0F, 0.0F);
    CHECK_NEAR(signals[SIGNAL_TLA].value, 33.0F, 0.0F);
}

static void TC_SIGNAL_013(void)
{
    begin();
    setSample(SIGNAL_N2, 82.0F, 81.0F);
    run(1U, false);
    setValid(SIGNAL_N2, false, false);
    setSample(SIGNAL_N2, 10.0F, 10.0F);
    for (uint32_t i = 1U; i <= 10U; i++)
    {
        run(1U, false);
        CHECK_NEAR(signals[SIGNAL_N2].value, 82.0F, 0.0F);
        CHECK(signals[SIGNAL_N2].isValid == (i < 5U));
    }
}

static void TC_SIGNAL_014(void)
{
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        const float32_t value = limits[s].nominal;

        begin();
        /* Two steps, because the tolerance of ITT is larger than its largest step */
        setSample(s, value, value + (limits[s].tolerance / 2.0F));
        run(1U, false);
        setSample(s, value, value + limits[s].tolerance);
        run(200U, false);
        CHECK(!states[s].disagreement.isConfirmed);
        setSample(s, value, value + limits[s].tolerance + 0.01F);
        run(4U, false);
        CHECK(!states[s].disagreement.isConfirmed);
        run(1U, false);
        /* Only PS3 is invalid during a disagreement */
        CHECK(states[s].disagreement.isConfirmed && (signals[s].isValid == (s != SIGNAL_PS3)));
        setSample(s, value, value + limits[s].tolerance);
        run(99U, false);
        CHECK(states[s].disagreement.isConfirmed && (signals[s].isValid == (s != SIGNAL_PS3)));
        run(1U, false);
        CHECK(!states[s].disagreement.isConfirmed && signals[s].isValid);
    }
}

static void TC_SIGNAL_015(void)
{
    /* Only one sensor is usable, so there is nothing to compare */
    for (uint32_t sensor = 0U; sensor < SENSOR_COUNT; sensor++)
    {
        begin();
        sensors[SIGNAL_ITT][sensor].value = 700.0F;
        run(20U, false);
        CHECK(isFaulty(SIGNAL_ITT, sensor));
        CHECK(!states[SIGNAL_ITT].disagreement.isConfirmed);
    }
}

static void TC_SIGNAL_016(void)
{
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        begin();
        setValid(s, false, false);
        run(5U, false);
        for (uint32_t other = 0U; other < SIGNAL_COUNT; other++)
        {
            CHECK(signals[other].isValid == (other != s));
        }
    }
}

void testSignal(void)
{
    static const testCase_t cases[] = {CASE(TC_SIGNAL_001), CASE(TC_SIGNAL_002), CASE(TC_SIGNAL_003), CASE(TC_SIGNAL_004),
                                       CASE(TC_SIGNAL_005), CASE(TC_SIGNAL_006), CASE(TC_SIGNAL_007), CASE(TC_SIGNAL_008),
                                       CASE(TC_SIGNAL_009), CASE(TC_SIGNAL_010), CASE(TC_SIGNAL_011), CASE(TC_SIGNAL_012),
                                       CASE(TC_SIGNAL_013), CASE(TC_SIGNAL_014), CASE(TC_SIGNAL_015), CASE(TC_SIGNAL_016)};

    testRun(cases, COUNT_OF(cases));
}
