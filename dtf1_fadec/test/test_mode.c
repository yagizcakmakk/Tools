/**
 * @file  test_mode.c
 * @brief Low-level tests of engine_mode.c
 */
#include "engine_mode.h"
#include "test.h"

static modeState_t  state;
static sample_t     signals[SIGNAL_COUNT];
static modeInputs_t inputs;

/* Given mode, no condition for a transition is fulfilled */
static void begin(engineMode_t mode)
{
    modeInit(&state);
    state.mode       = mode;
    state.ittAtLight = 100.0F;
    inputs           = (modeInputs_t){true, true, false, false, false};
    for (uint32_t i = 0U; i < SIGNAL_COUNT; i++)
    {
        signals[i].isValid = true;
    }
    signals[SIGNAL_N1].value  = 0.0F;
    signals[SIGNAL_N2].value  = (mode == MODE_RUN) ? 60.0F : 10.0F;
    signals[SIGNAL_ITT].value = 100.0F;
    signals[SIGNAL_PS3].value = 101.0F;
    signals[SIGNAL_TLA].value = 0.0F;
}

static void run(uint32_t cycles)
{
    for (uint32_t i = 0U; i < cycles; i++)
    {
        modeUpdate(&state, signals, &inputs);
    }
}

static bool isAborted(abortReason_t reason)
{
    return (state.mode == MODE_ABORT) && (state.abortReason == reason);
}

static void TC_MODE_001(void)
{
    memset(&state, 0x55, sizeof(state));
    modeInit(&state);
    CHECK((state.mode == MODE_OFF) && (state.abortReason == ABORT_NONE) && (state.cycles == 0U));
    CHECK_NEAR(state.ittAtLight, 0.0F, 0.0F);
}

static void TC_MODE_002(void)
{
    for (int32_t mode = 0; mode <= 6; mode++)
    {
        begin((engineMode_t)mode);
        state.abortReason = ABORT_HUNG;
        inputs.isMasterOn = false;
        run(1U);
        CHECK((state.mode == MODE_OFF) && (state.abortReason == ABORT_HUNG));
    }
}

static void TC_MODE_003(void)
{
    begin(MODE_OFF);
    state.abortReason = ABORT_HUNG;
    run(1U);
    CHECK((state.mode == MODE_TEST) && (state.abortReason == ABORT_NONE));
    /* Each condition alone keeps the engine off */
    begin(MODE_OFF);
    state.abortReason = ABORT_HUNG;
    inputs.isMasterOn = false;
    run(10U);
    CHECK(state.mode == MODE_OFF);
    inputs.isMasterOn  = true;
    inputs.isInControl = false;
    run(10U);
    CHECK(state.mode == MODE_OFF);
    inputs.isInControl          = true;
    signals[SIGNAL_ITT].isValid = false;
    run(10U);
    CHECK((state.mode == MODE_OFF) && (state.abortReason == ABORT_HUNG));
    signals[SIGNAL_ITT].isValid = true;
    signals[SIGNAL_ITT].value   = ABOVE(250.0F);
    signals[SIGNAL_N2].value    = 50.0F;
    run(10U);
    CHECK(state.mode == MODE_OFF);
    signals[SIGNAL_ITT].value = 250.0F;
    signals[SIGNAL_N2].value  = ABOVE(50.0F);
    run(10U);
    CHECK((state.mode == MODE_OFF) && (state.abortReason == ABORT_HUNG));
    /* Both at their limits */
    signals[SIGNAL_N2].value = 50.0F;
    run(1U);
    CHECK((state.mode == MODE_TEST) && (state.abortReason == ABORT_NONE));
}

static void TC_MODE_004(void)
{
    begin(MODE_OFF);
    run(1U);
    inputs.isTestPassed = true;
    run(49U);
    CHECK(state.mode == MODE_TEST);
    run(1U);
    CHECK(state.mode == MODE_CRANK);
}

static void TC_MODE_005(void)
{
    begin(MODE_OFF);
    run(50U);
    CHECK(state.mode == MODE_TEST);
    run(1U);
    CHECK(isAborted(ABORT_TEST));
}

static void TC_MODE_006(void)
{
    begin(MODE_CRANK);
    signals[SIGNAL_N2].value  = BELOW(20.0F);
    signals[SIGNAL_ITT].value = 150.0F;
    run(10U);
    CHECK(state.mode == MODE_CRANK);
    signals[SIGNAL_N2].value  = 20.0F;
    signals[SIGNAL_ITT].value = 140.0F;
    run(1U);
    CHECK(state.mode == MODE_LIGHT);
    CHECK_NEAR(state.ittAtLight, 140.0F, 0.0F);
}

static void TC_MODE_007(void)
{
    begin(MODE_CRANK);
    run(1999U);
    CHECK(state.mode == MODE_CRANK);
    run(1U);
    CHECK(isAborted(ABORT_CRANK));
    begin(MODE_LIGHT);
    run(999U);
    CHECK(state.mode == MODE_LIGHT);
    run(1U);
    CHECK(isAborted(ABORT_LIGHT));
    begin(MODE_ACCEL);
    run(5999U);
    CHECK(state.mode == MODE_ACCEL);
    run(1U);
    CHECK(isAborted(ABORT_HUNG));
}

static void TC_MODE_008(void)
{
    /* ITT at fuel opening: 100 degC */
    begin(MODE_LIGHT);
    signals[SIGNAL_ITT].value = BELOW(150.0F);
    run(10U);
    CHECK(state.mode == MODE_LIGHT);
    signals[SIGNAL_ITT].value = 150.0F;
    run(1U);
    CHECK(state.mode == MODE_ACCEL);
}

static void TC_MODE_009(void)
{
    begin(MODE_ACCEL);
    signals[SIGNAL_N2].value = BELOW(58.0F);
    run(10U);
    CHECK(state.mode == MODE_ACCEL);
    signals[SIGNAL_N2].value = 58.0F;
    run(1U);
    CHECK((state.mode == MODE_RUN) && (state.abortReason == ABORT_NONE));
}

static void TC_MODE_010(void)
{
    static const engineMode_t modes[] = {MODE_TEST, MODE_CRANK, MODE_LIGHT, MODE_ACCEL};

    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        begin(modes[i]);
        state.ittAtLight          = 580.0F;
        signals[SIGNAL_ITT].value = 600.0F;
        run(1U);
        CHECK(state.mode == modes[i]);
        signals[SIGNAL_ITT].value = ABOVE(600.0F);
        run(1U);
        CHECK(isAborted(ABORT_HOT));
    }
}

static void TC_MODE_011(void)
{
    static const engineMode_t modes[] = {MODE_TEST, MODE_CRANK, MODE_LIGHT, MODE_ACCEL};

    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        begin(modes[i]);
        signals[SIGNAL_ITT].isValid = false;
        run(1U);
        CHECK(isAborted(ABORT_HOT));
    }
}

static void TC_MODE_012(void)
{
    begin(MODE_RUN);
    signals[SIGNAL_N2].value = 50.0F;
    run(10U);
    CHECK(state.mode == MODE_RUN);
    signals[SIGNAL_N2].value = BELOW(50.0F);
    run(1U);
    CHECK(isAborted(ABORT_FLAMEOUT));
}

static void TC_MODE_013(void)
{
    /* Nothing else ends MODE_RUN */
    begin(MODE_RUN);
    signals[SIGNAL_ITT].value   = 1200.0F;
    signals[SIGNAL_ITT].isValid = false;
    signals[SIGNAL_PS3].isValid = false;
    signals[SIGNAL_TLA].isValid = false;
    inputs.isInControl          = false;
    run(10000U);
    CHECK((state.mode == MODE_RUN) && (state.abortReason == ABORT_NONE));
}

static void TC_MODE_014(void)
{
    for (int32_t mode = 0; mode <= 6; mode++)
    {
        begin((engineMode_t)mode);
        state.abortReason      = ABORT_HUNG;
        inputs.isChannelFailed = true;
        inputs.isInControl     = false;
        run(1U);
        if (mode == 0)
        {
            CHECK((state.mode == MODE_OFF) && (state.abortReason == ABORT_HUNG));
        }
        else
        {
            CHECK(isAborted((mode == 6) ? ABORT_HUNG : ABORT_NO_CONTROL));
        }
    }
}

static void TC_MODE_015(void)
{
    for (int32_t mode = 0; mode <= 6; mode++)
    {
        begin((engineMode_t)mode);
        state.abortReason         = ABORT_HUNG;
        inputs.isOverspeedTripped = true;
        inputs.isInControl        = false;
        run(1U);
        if (mode <= 1)
        {
            CHECK((state.mode == (engineMode_t)mode) && (state.abortReason == ABORT_HUNG));
        }
        else
        {
            CHECK(isAborted((mode == 6) ? ABORT_HUNG : ABORT_OVERSPEED));
        }
    }
}

static void TC_MODE_016(void)
{
    begin((engineMode_t)7);
    run(1U);
    CHECK(isAborted(ABORT_BAD_MODE));
    begin((engineMode_t)127);
    run(1U);
    CHECK(isAborted(ABORT_BAD_MODE));
}

static void TC_MODE_017(void)
{
    begin(MODE_ABORT);
    state.abortReason         = ABORT_LIGHT;
    signals[SIGNAL_N2].value  = 60.0F;
    signals[SIGNAL_ITT].value = 500.0F;
    inputs.isTestPassed       = true;
    run(10000U);
    CHECK(isAborted(ABORT_LIGHT));
    inputs.isMasterOn = false;
    run(1U);
    CHECK(state.mode == MODE_OFF);
}

static void TC_MODE_018(void)
{
    /* All conditions of MODE_ACCEL at once, then without the first one */
    begin(MODE_ACCEL);
    state.cycles              = 5999U;
    signals[SIGNAL_N2].value  = 60.0F;
    signals[SIGNAL_ITT].value = 700.0F;
    inputs                    = (modeInputs_t){false, true, true, true, true};
    run(1U);
    CHECK(state.mode == MODE_OFF);
    state.mode        = MODE_ACCEL;
    inputs.isMasterOn = true;
    run(1U);
    CHECK(isAborted(ABORT_NO_CONTROL));
    state.mode             = MODE_ACCEL;
    inputs.isChannelFailed = false;
    run(1U);
    CHECK(isAborted(ABORT_OVERSPEED));
    state.mode                = MODE_ACCEL;
    inputs.isOverspeedTripped = false;
    run(1U);
    CHECK(isAborted(ABORT_HOT));
    /* The aim is reached in the last possible cycle */
    state.mode                = MODE_ACCEL;
    state.cycles              = 5999U;
    signals[SIGNAL_ITT].value = 500.0F;
    run(1U);
    CHECK(state.mode == MODE_RUN);
    /* One transition per call: the conditions of the next mode are fulfilled, too */
    begin(MODE_CRANK);
    signals[SIGNAL_N2].value = 60.0F;
    run(1U);
    CHECK(state.mode == MODE_LIGHT);
}

/* The other channel is in control and sends this mode and this reason */
static void track(engineMode_t mode, abortReason_t reason, float32_t itt)
{
    const channelData_t crossData = {HEALTH_GOOD, mode, 0.0F, true, true, reason};

    modeTrack(&state, &crossData, itt);
}

static void TC_MODE_019(void)
{
    /* A channel that follows into MODE_LIGHT keeps the ITT of the last cycle before it */
    begin(MODE_TEST);
    state.cycles = 30U;
    state.abortReason = ABORT_HUNG;
    track(MODE_CRANK, ABORT_NONE, 210.0F);
    CHECK((state.mode == MODE_CRANK) && (state.cycles == 0U) && (state.abortReason == ABORT_NONE));
    CHECK_NEAR(state.ittAtLight, 210.0F, 0.0F);
    track(MODE_LIGHT, ABORT_NONE, 230.0F);
    CHECK(state.mode == MODE_LIGHT);
    CHECK_NEAR(state.ittAtLight, 210.0F, 0.0F);
    track(MODE_RUN, ABORT_NONE, 480.0F);
    CHECK(state.mode == MODE_RUN);
    CHECK_NEAR(state.ittAtLight, 480.0F, 0.0F);
    track(MODE_ABORT, ABORT_FLAMEOUT, 480.0F);
    CHECK(isAborted(ABORT_FLAMEOUT));
    /* The time limit starts again */
    begin(MODE_LIGHT);
    run(900U);
    track(MODE_LIGHT, ABORT_NONE, 100.0F);
    run(999U);
    CHECK(state.mode == MODE_LIGHT);
    run(1U);
    CHECK(isAborted(ABORT_LIGHT));
}

static bool areCommands(engineMode_t mode, bool isFuelValveOpen, bool isIgnitionOn, bool isStarterOn)
{
    const modeCommands_t commands = modeGetCommands(mode);

    return (commands.isFuelValveOpen == isFuelValveOpen) && (commands.isIgnitionOn == isIgnitionOn)
           && (commands.isStarterOn == isStarterOn);
}

static void TC_MODE_020(void)
{
    CHECK(areCommands(MODE_OFF, false, false, false));
    CHECK(areCommands(MODE_TEST, false, false, false));
    CHECK(areCommands(MODE_CRANK, false, false, true));
    CHECK(areCommands(MODE_LIGHT, true, true, true));
    CHECK(areCommands(MODE_ACCEL, true, true, true));
    CHECK(areCommands(MODE_RUN, true, false, false));
    CHECK(areCommands(MODE_ABORT, false, false, false));
}

static void TC_MODE_021(void)
{
    CHECK(areCommands((engineMode_t)7, false, false, false));
    CHECK(areCommands((engineMode_t)127, false, false, false));
}

void testMode(void)
{
    static const testCase_t cases[] = {
        CASE(TC_MODE_001), CASE(TC_MODE_002), CASE(TC_MODE_003), CASE(TC_MODE_004), CASE(TC_MODE_005), CASE(TC_MODE_006),
        CASE(TC_MODE_007), CASE(TC_MODE_008), CASE(TC_MODE_009), CASE(TC_MODE_010), CASE(TC_MODE_011), CASE(TC_MODE_012),
        CASE(TC_MODE_013), CASE(TC_MODE_014), CASE(TC_MODE_015), CASE(TC_MODE_016), CASE(TC_MODE_017), CASE(TC_MODE_018),
        CASE(TC_MODE_019), CASE(TC_MODE_020), CASE(TC_MODE_021)};

    testRun(cases, COUNT_OF(cases));
}
