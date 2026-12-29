/**
 * @file  test_fuel.c
 * @brief Low-level tests of fuel_control.c
 */
#include "fuel_control.h"
#include "test.h"

#define TOLERANCE 0.001F /* kg/h */

static fuelState_t state;
static sample_t    signals[SIGNAL_COUNT];

static void setSignals(float32_t n1, float32_t n2, float32_t itt, float32_t ps3, float32_t tla)
{
    const float32_t values[SIGNAL_COUNT] = {n1, n2, itt, ps3, tla};

    for (uint32_t i = 0U; i < SIGNAL_COUNT; i++)
    {
        signals[i].value   = values[i];
        signals[i].isValid = true;
    }
}

/* Stationary point in MODE_RUN: N1 is 1 % below the demand of 88 %, all limits are far away. The change is +0.25 kg/h */
static void begin(void)
{
    setSignals(87.0F, 90.0F, 700.0F, 1500.0F, 60.0F);
    state = (fuelState_t){300.0F, 87.0F, 90.0F, 700.0F};
}

static float32_t run(engineMode_t mode)
{
    fuelUpdate(&state, signals, mode);
    return state.fuelFlow;
}

static void TC_FUEL_001(void)
{
    memset(&state, 0x55, sizeof(state));
    fuelInit(&state);
    CHECK_NEAR(state.fuelFlow, 0.0F, 0.0F);
    CHECK_NEAR(state.n1, 0.0F, 0.0F);
    CHECK_NEAR(state.n2, 0.0F, 0.0F);
    CHECK_NEAR(state.itt, 0.0F, 0.0F);
}

static void TC_FUEL_002(void)
{
    static const engineMode_t modes[] = {MODE_OFF, MODE_TEST, MODE_CRANK, MODE_ABORT};

    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        begin();
        CHECK_NEAR(run(modes[i]), 0.0F, 0.0F);
    }
}

static void TC_FUEL_003(void)
{
    begin();
    CHECK_NEAR(run((engineMode_t)7), 0.0F, 0.0F);
    begin();
    CHECK_NEAR(run((engineMode_t)127), 0.0F, 0.0F);
}

static void TC_FUEL_004(void)
{
    begin();
    CHECK_NEAR(run(MODE_LIGHT), 40.0F, 0.0F);
}

static void TC_FUEL_005(void)
{
    static const float32_t points[][2] = {{10.0F, 45.0F}, {20.0F, 45.0F}, {30.0F, 55.0F}, {40.0F, 65.0F},
                                          {49.0F, 80.0F}, {58.0F, 95.0F}, {70.0F, 95.0F}};

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        begin();
        signals[SIGNAL_N2].value = points[i][0];
        CHECK_NEAR(run(MODE_ACCEL), points[i][1], TOLERANCE);
    }
}

static void TC_FUEL_006(void)
{
    /* Lever angle and N1 demand. N1 is steady 1 % below and 1 % above the demand */
    static const float32_t points[][2] = {{-2.0F, 28.0F}, {0.0F, 28.0F},  {10.0F, 39.0F}, {20.0F, 50.0F},
                                          {30.0F, 61.0F}, {40.0F, 72.0F}, {50.0F, 80.0F}, {60.0F, 88.0F},
                                          {69.0F, 94.0F}, {78.0F, 100.0F}, {82.0F, 100.0F}};

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        for (float32_t error = -1.0F; error <= 1.0F; error += 2.0F)
        {
            begin();
            signals[SIGNAL_TLA].value = points[i][0];
            signals[SIGNAL_N1].value  = points[i][1] - error;
            state.n1                  = points[i][1] - error;
            CHECK_NEAR(run(MODE_RUN), 300.0F + (0.25F * error), TOLERANCE);
        }
    }
}

static void TC_FUEL_007(void)
{
    /* Moving signals: integral * error - proportional * change */
    begin();
    state.n1 = 86.9F;
    CHECK_NEAR(run(MODE_RUN), 300.0F + 0.25F - 1.8F, TOLERANCE);
    begin();
    state.n1 = 87.1F;
    CHECK_NEAR(run(MODE_RUN), 300.0F + 0.25F + 1.8F, TOLERANCE);
}

static void TC_FUEL_008(void)
{
    begin();
    signals[SIGNAL_N1].value = 60.0F;
    state.n1                 = 60.0F;
    signals[SIGNAL_N2].value = 101.5F;
    state.n2                 = 101.0F;
    CHECK_NEAR(run(MODE_RUN), 300.0F - 0.25F - 10.0F, TOLERANCE);
    /* Steady at the limit: the fuel flow stays, although N1 asks for more */
    begin();
    signals[SIGNAL_N1].value = 60.0F;
    state.n1                 = 60.0F;
    signals[SIGNAL_N2].value = 101.0F;
    state.n2                 = 101.0F;
    CHECK_NEAR(run(MODE_RUN), 300.0F, TOLERANCE);
}

static void TC_FUEL_009(void)
{
    begin();
    signals[SIGNAL_N1].value  = 60.0F;
    state.n1                  = 60.0F;
    signals[SIGNAL_ITT].value = 870.0F;
    state.itt                 = 865.0F;
    CHECK_NEAR(run(MODE_RUN), 300.0F - 0.3F - 4.0F, TOLERANCE);
    begin();
    signals[SIGNAL_N1].value  = 60.0F;
    state.n1                  = 60.0F;
    signals[SIGNAL_ITT].value = 860.0F;
    state.itt                 = 860.0F;
    CHECK_NEAR(run(MODE_RUN), 300.0F, TOLERANCE);
    /* N1 above its demand: the N1 loop wins although ITT is above the limit */
    begin();
    signals[SIGNAL_N1].value  = 98.0F;
    state.n1                  = 98.0F;
    signals[SIGNAL_ITT].value = 861.0F;
    state.itt                 = 861.0F;
    CHECK_NEAR(run(MODE_RUN), 300.0F - 2.5F, TOLERANCE);
}

static void TC_FUEL_010(void)
{
    /* ITT invalid: demand not above 85 %, the ITT loop is off */
    begin();
    signals[SIGNAL_ITT]       = (sample_t){1100.0F, false};
    signals[SIGNAL_TLA].value = 78.0F;
    signals[SIGNAL_N1].value  = 84.0F;
    state.n1                  = 84.0F;
    CHECK_NEAR(run(MODE_RUN), 300.25F, TOLERANCE);
    /* A smaller demand stays as it is */
    begin();
    signals[SIGNAL_ITT].isValid = false;
    signals[SIGNAL_TLA].value   = 40.0F;
    signals[SIGNAL_N1].value    = 73.0F;
    state.n1                    = 73.0F;
    CHECK_NEAR(run(MODE_RUN), 299.75F, TOLERANCE);
}

static void TC_FUEL_011(void)
{
    begin();
    signals[SIGNAL_TLA].isValid = false;
    signals[SIGNAL_N1].value    = 29.0F;
    state.n1                    = 29.0F;
    CHECK_NEAR(run(MODE_RUN), 299.75F, TOLERANCE);
}

static void TC_FUEL_012(void)
{
    /* Largest ratio over N2 at PS3 = 800 kPa */
    static const float32_t points[][2] = {{45.0F, 0.34F}, {50.0F, 0.34F}, {60.0F, 0.37F}, {70.0F, 0.40F}, {80.0F, 0.40F},
                                          {90.0F, 0.40F}, {95.0F, 0.38F}, {100.0F, 0.36F}, {100.5F, 0.36F}};

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        const float32_t largest = points[i][1] * 800.0F;

        begin();
        signals[SIGNAL_PS3].value = 800.0F;
        signals[SIGNAL_N2].value  = points[i][0];
        state.n2                  = points[i][0];
        state.fuelFlow            = largest - 0.1F;
        CHECK_NEAR(run(MODE_RUN), largest, TOLERANCE);
        state.fuelFlow = largest - 0.3F;
        CHECK_NEAR(run(MODE_RUN), largest - 0.05F, TOLERANCE);
    }
}

static void TC_FUEL_013(void)
{
    /* Smallest ratio 0.10 */
    begin();
    signals[SIGNAL_TLA].value = 0.0F;
    state.fuelFlow            = 151.0F;
    CHECK_NEAR(run(MODE_RUN), 150.0F, TOLERANCE);
    state.fuelFlow = 170.0F;
    CHECK_NEAR(run(MODE_RUN), 170.0F - (0.25F * 59.0F), TOLERANCE);
}

static void TC_FUEL_014(void)
{
    begin();
    signals[SIGNAL_PS3] = (sample_t){2000.0F, false};
    CHECK_NEAR(run(MODE_RUN), 300.0F, 0.0F);
    /* It may still fall, but not below 50 kg/h */
    signals[SIGNAL_TLA].value = 0.0F;
    CHECK_NEAR(run(MODE_RUN), 300.0F - (0.25F * 59.0F), TOLERANCE);
    state.fuelFlow = 52.0F;
    CHECK_NEAR(run(MODE_RUN), 50.0F, 0.0F);
}

static void TC_FUEL_015(void)
{
    begin();
    signals[SIGNAL_PS3].value = 2500.0F;
    state.fuelFlow            = 599.9F;
    CHECK_NEAR(run(MODE_RUN), 600.0F, 0.0F);
    /* 50 kg/h has priority over the largest ratio */
    begin();
    signals[SIGNAL_PS3].value = 100.0F;
    CHECK_NEAR(run(MODE_RUN), 50.0F, 0.0F);
}

static void TC_FUEL_016(void)
{
    /* No wind-up: 5 s at the ratio limit with a large N1 error, then the lever is pulled back */
    begin();
    signals[SIGNAL_N1].value  = 50.0F;
    state.n1                  = 50.0F;
    signals[SIGNAL_PS3].value = 800.0F;
    for (uint32_t i = 0U; i < 500U; i++)
    {
        (void)run(MODE_RUN);
    }
    CHECK_NEAR(state.fuelFlow, 320.0F, TOLERANCE);
    signals[SIGNAL_TLA].value = 18.0F;
    CHECK_NEAR(run(MODE_RUN), 320.0F - (0.25F * 2.2F), TOLERANCE);
}

static void TC_FUEL_017(void)
{
    static const engineMode_t modes[] = {MODE_OFF, MODE_LIGHT, MODE_ACCEL, MODE_RUN};

    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        begin();
        setSignals(51.0F, 61.0F, 710.0F, 1500.0F, 60.0F);
        (void)run(modes[i]);
        CHECK_NEAR(state.n1, 51.0F, 0.0F);
        CHECK_NEAR(state.n2, 61.0F, 0.0F);
        CHECK_NEAR(state.itt, 710.0F, 0.0F);
    }
    begin();
    setSignals(52.0F, 62.0F, 720.0F, 1500.0F, 60.0F);
    fuelTrack(&state, signals, 200.0F);
    CHECK_NEAR(state.n1, 52.0F, 0.0F);
    CHECK_NEAR(state.n2, 62.0F, 0.0F);
    CHECK_NEAR(state.itt, 720.0F, 0.0F);
}

static void TC_FUEL_018(void)
{
    static const float32_t points[][2] = {{0.0F, 0.0F}, {40.0F, 40.0F}, {600.0F, 600.0F}};

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        begin();
        fuelTrack(&state, signals, points[i][0]);
        CHECK_NEAR(state.fuelFlow, points[i][1], 0.0F);
    }
}

static void TC_FUEL_019(void)
{
    static const float32_t points[][2] = {{-1.0F, 0.0F}, {601.0F, 600.0F}, {NAN, 0.0F}, {INFINITY, 600.0F}, {-INFINITY, 0.0F}};

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        begin();
        fuelTrack(&state, signals, points[i][0]);
        CHECK_NEAR(state.fuelFlow, points[i][1], 0.0F);
    }
}

void testFuel(void)
{
    static const testCase_t cases[] = {
        CASE(TC_FUEL_001), CASE(TC_FUEL_002), CASE(TC_FUEL_003), CASE(TC_FUEL_004), CASE(TC_FUEL_005), CASE(TC_FUEL_006),
        CASE(TC_FUEL_007), CASE(TC_FUEL_008), CASE(TC_FUEL_009), CASE(TC_FUEL_010), CASE(TC_FUEL_011), CASE(TC_FUEL_012),
        CASE(TC_FUEL_013), CASE(TC_FUEL_014), CASE(TC_FUEL_015), CASE(TC_FUEL_016), CASE(TC_FUEL_017), CASE(TC_FUEL_018),
        CASE(TC_FUEL_019)};

    testRun(cases, COUNT_OF(cases));
}
