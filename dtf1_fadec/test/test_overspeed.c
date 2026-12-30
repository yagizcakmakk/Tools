/**
 * @file  test_overspeed.c
 * @brief Low-level tests of overspeed.c
 */
#include "overspeed.h"
#include "test.h"

static const float32_t limits[SPOOL_COUNT] = {107.0F, 106.0F};

static overspeed_t state;
static sample_t    sensors[SIGNAL_COUNT][SENSOR_COUNT];
static bool        isTripped;

static void run(uint32_t cycles, engineMode_t mode, bool isCoilOn)
{
    for (uint32_t i = 0U; i < cycles; i++)
    {
        isTripped = overspeedUpdate(&state, (const sample_t(*)[SENSOR_COUNT])sensors, mode, isCoilOn);
    }
}

static void setSpeed(uint32_t spool, float32_t own, float32_t cross)
{
    sensors[spool][SENSOR_OWN]   = (sample_t){own, true};
    sensors[spool][SENSOR_CROSS] = (sample_t){cross, true};
}

/* Both spools at a normal speed */
static void begin(void)
{
    overspeedInit(&state);
    setSpeed(SIGNAL_N1, 88.0F, 88.0F);
    setSpeed(SIGNAL_N2, 93.0F, 93.0F);
}

static void TC_OVERSPEED_001(void)
{
    memset(&state, 1, sizeof(state));
    overspeedInit(&state);
    CHECK((state.cycles[0] == 0U) && (state.cycles[1] == 0U));
    CHECK(!state.isLatched && !state.isCoilOffSeen && !state.isTestPassed);
}

static void TC_OVERSPEED_002(void)
{
    for (uint32_t spool = 0U; spool < SPOOL_COUNT; spool++)
    {
        begin();
        setSpeed(spool, limits[spool], limits[spool]);
        run(10U, MODE_RUN, false);
        CHECK(!isTripped);
        setSpeed(spool, ABOVE(limits[spool]), ABOVE(limits[spool]));
        run(2U, MODE_RUN, false);
        CHECK(!isTripped);
        run(1U, MODE_RUN, false);
        CHECK(isTripped);
        run(10U, MODE_RUN, false);
        CHECK(isTripped && (state.cycles[spool] == 3U) && (state.cycles[1U - spool] == 0U));
    }
}

static void TC_OVERSPEED_003(void)
{
    begin();
    for (uint32_t i = 0U; i < 5U; i++)
    {
        setSpeed(SIGNAL_N1, 110.0F, 110.0F);
        run(2U, MODE_RUN, false);
        CHECK(!isTripped);
        setSpeed(SIGNAL_N1, 107.0F, 107.0F);
        run(1U, MODE_RUN, false);
        CHECK(!isTripped);
    }
    /* The cycles of the two spools do not add up */
    setSpeed(SIGNAL_N1, 110.0F, 110.0F);
    run(2U, MODE_RUN, false);
    setSpeed(SIGNAL_N1, 88.0F, 88.0F);
    setSpeed(SIGNAL_N2, 110.0F, 110.0F);
    run(2U, MODE_RUN, false);
    CHECK(!isTripped);
}

static void TC_OVERSPEED_004(void)
{
    for (uint32_t spool = 0U; spool < SPOOL_COUNT; spool++)
    {
        begin();
        setSpeed(spool, 130.0F, 90.0F);
        run(10U, MODE_RUN, false);
        CHECK(!isTripped);
        setSpeed(spool, 90.0F, 130.0F);
        run(10U, MODE_RUN, false);
        CHECK(!isTripped);
    }
}

static void TC_OVERSPEED_005(void)
{
    begin();
    setSpeed(SIGNAL_N1, 110.0F, 20.0F);
    run(10U, MODE_RUN, false);
    CHECK(!isTripped);
    setSpeed(SIGNAL_N1, 110.0F, BELOW(20.0F));
    run(3U, MODE_RUN, false);
    CHECK(isTripped);
    begin();
    setSpeed(SIGNAL_N2, 0.0F, 110.0F);
    run(3U, MODE_RUN, false);
    CHECK(isTripped);
}

static void TC_OVERSPEED_006(void)
{
    begin();
    setSpeed(SIGNAL_N1, 110.0F, 88.0F);
    sensors[SIGNAL_N1][SENSOR_CROSS].isValid = false;
    run(3U, MODE_RUN, false);
    CHECK(isTripped);
    begin();
    setSpeed(SIGNAL_N1, NAN, 110.0F);
    run(3U, MODE_RUN, false);
    CHECK(isTripped);
    /* No usable sensor */
    begin();
    setSpeed(SIGNAL_N1, 110.0F, 110.0F);
    sensors[SIGNAL_N1][SENSOR_OWN].isValid   = false;
    sensors[SIGNAL_N1][SENSOR_CROSS].isValid = false;
    setSpeed(SIGNAL_N2, NAN, 0.0F);
    run(10U, MODE_RUN, false);
    CHECK(!isTripped);
}

static void TC_OVERSPEED_007(void)
{
    static const engineMode_t modes[] = {MODE_CRANK, MODE_LIGHT, MODE_ACCEL, MODE_RUN, MODE_ABORT};

    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        begin();
        setSpeed(SIGNAL_N2, 110.0F, 110.0F);
        run(3U, modes[i], false);
        CHECK(isTripped && state.isLatched);
        setSpeed(SIGNAL_N2, 0.0F, 0.0F);
        run(1000U, MODE_ABORT, true);
        CHECK(isTripped && state.isLatched);
        run(1U, MODE_OFF, true);
        CHECK(!isTripped && !state.isLatched);
    }
}

static void TC_OVERSPEED_008(void)
{
    begin();
    setSpeed(SIGNAL_N1, 110.0F, 110.0F);
    run(3U, MODE_OFF, false);
    CHECK(isTripped && !state.isLatched);
    setSpeed(SIGNAL_N1, 88.0F, 88.0F);
    run(1U, MODE_OFF, true);
    CHECK(!isTripped);
}

static void TC_OVERSPEED_009(void)
{
    begin();
    setSpeed(SIGNAL_N1, 0.0F, 0.0F);
    setSpeed(SIGNAL_N2, 0.0F, 0.0F);
    run(1U, MODE_OFF, false);
    run(2U, MODE_TEST, false);
    CHECK(!isTripped);
    run(1U, MODE_TEST, false);
    CHECK(isTripped && !state.isLatched);
    CHECK((state.cycles[0] == 3U) && (state.cycles[1] == 3U));
    run(47U, MODE_TEST, true);
    CHECK(isTripped && !state.isLatched);
    /* The simulated samples are not used any more */
    run(1U, MODE_CRANK, true);
    CHECK(!isTripped && !state.isLatched);
    CHECK((state.cycles[0] == 0U) && (state.cycles[1] == 0U));
}

static void TC_OVERSPEED_010(void)
{
    begin();
    run(1U, MODE_OFF, false);
    CHECK(state.isCoilOffSeen);
    run(3U, MODE_TEST, false);
    CHECK(!state.isTestPassed);
    run(1U, MODE_TEST, true);
    CHECK(state.isTestPassed);
    run(1U, MODE_TEST, false);
    run(10U, MODE_RUN, false);
    CHECK(state.isTestPassed);
    run(1U, MODE_OFF, false);
    CHECK(!state.isTestPassed);
}

static void TC_OVERSPEED_011(void)
{
    /* Current before the test */
    begin();
    run(5U, MODE_OFF, false);
    run(1U, MODE_OFF, true);
    CHECK(!state.isCoilOffSeen);
    run(50U, MODE_TEST, true);
    CHECK(!state.isTestPassed);
    /* No current during the test */
    begin();
    run(1U, MODE_OFF, false);
    run(50U, MODE_TEST, false);
    CHECK(!state.isTestPassed);
    /* Current before the trip command is given */
    begin();
    run(1U, MODE_OFF, false);
    run(2U, MODE_TEST, true);
    CHECK(!state.isTestPassed);
    /* Only one spool has reached the 3rd cycle: trip command, but not passed */
    for (uint32_t spool = 0U; spool < SPOOL_COUNT; spool++)
    {
        begin();
        run(1U, MODE_OFF, false);
        state.cycles[spool] = 2U;
        run(1U, MODE_TEST, true);
        CHECK(isTripped && !state.isTestPassed);
        run(1U, MODE_TEST, true);
        CHECK(isTripped && !state.isTestPassed);
        run(1U, MODE_TEST, true);
        CHECK(isTripped && state.isTestPassed);
    }
    /* A real trip in another mode is not a test */
    begin();
    run(1U, MODE_OFF, false);
    setSpeed(SIGNAL_N1, 110.0F, 110.0F);
    run(5U, MODE_RUN, true);
    CHECK(isTripped && !state.isTestPassed);
}

void testOverspeed(void)
{
    static const testCase_t cases[] = {CASE(TC_OVERSPEED_001), CASE(TC_OVERSPEED_002), CASE(TC_OVERSPEED_003),
                                       CASE(TC_OVERSPEED_004), CASE(TC_OVERSPEED_005), CASE(TC_OVERSPEED_006),
                                       CASE(TC_OVERSPEED_007), CASE(TC_OVERSPEED_008), CASE(TC_OVERSPEED_009),
                                       CASE(TC_OVERSPEED_010), CASE(TC_OVERSPEED_011)};

    testRun(cases, COUNT_OF(cases));
}
