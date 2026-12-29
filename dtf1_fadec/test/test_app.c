/**
 * @file  test_app.c
 * @brief Low-level tests of eec_app.c. The state of the module is read and set directly.
 */
#include "eec_app.h"
#include "test.h"

static eecApp_t     app;
static eecInputs_t  inputs;
static eecOutputs_t outputs;

static void step(uint32_t cycles)
{
    for (uint32_t i = 0U; i < cycles; i++)
    {
        eecAppStep(&app, &inputs, &outputs);
    }
}

static void setSensors(uint32_t signal, float32_t value)
{
    inputs.sensors[signal][SENSOR_OWN]   = (sample_t){value, true};
    inputs.sensors[signal][SENSOR_CROSS] = (sample_t){value, true};
}

/* Channel A or B in control or standby in the given mode, all sensors healthy, steady at N1 = 88 % */
static void begin(bool isChannelA, bool isInControl, engineMode_t mode)
{
    memset(&inputs, 0, sizeof(inputs));
    setSensors(SIGNAL_N1, 88.0F);
    setSensors(SIGNAL_N2, 93.0F);
    setSensors(SIGNAL_ITT, 500.0F);
    setSensors(SIGNAL_PS3, 1500.0F);
    setSensors(SIGNAL_TLA, 60.0F);
    inputs.isPlatformOk     = true;
    inputs.isFuelValveOk    = true;
    inputs.isCrossDataValid = true;
    inputs.crossData        = (channelData_t){HEALTH_GOOD, mode, 374.0F, !isInControl, true, ABORT_NONE};
    inputs.isCrossInControl = !isInControl;
    eecAppInit(&app, isChannelA);
    step(101U);
    inputs.isMasterOn          = true;
    app.mode.mode              = mode;
    app.overspeed.isTestPassed = true;
    app.ownData.mode           = mode;
    app.ownData.health         = HEALTH_GOOD;
    app.ownData.isInControl    = isInControl;
    app.fuel.fuelFlow          = 374.0F;
}

static void TC_APP_001(void)
{
    for (uint32_t i = 0U; i < 2U; i++)
    {
        memset(&app, (int)i, sizeof(app));
        eecAppInit(&app, i == 0U);
        CHECK(app.isChannelA == (i == 0U));
        CHECK(!app.isFuelValveFaulty);
        CHECK((app.ownData.health == HEALTH_FAILED) && (app.ownData.mode == MODE_OFF));
        CHECK(!app.ownData.isInControl && !app.ownData.isReceiving && (app.ownData.abortReason == ABORT_NONE));
        CHECK_NEAR(app.ownData.fuelFlow, 0.0F, 0.0F);
        CHECK(app.signals[SIGNAL_TLA].sensors[SENSOR_CROSS].fault.isConfirmed);
        CHECK(!app.overspeed.isLatched && (app.overspeed.cycles[1] == 0U));
        CHECK((app.mode.mode == MODE_OFF) && (app.mode.abortReason == ABORT_NONE));
        CHECK_NEAR(app.fuel.fuelFlow, 0.0F, 0.0F);
    }
}

static void TC_APP_002(void)
{
    /* The signal selection and the overspeed protection use the mode of the last cycle */
    begin(true, true, MODE_RUN);
    inputs.isMasterOn = false;
    setSensors(SIGNAL_N1, 50.0F);
    step(1U);
    CHECK(outputs.ownData.mode == MODE_OFF);
    CHECK_NEAR(app.signals[SIGNAL_N1].value, 88.0F, 0.0F);
    step(1U);
    CHECK_NEAR(app.signals[SIGNAL_N1].value, 50.0F, 0.0F);
    /* A sample of this cycle has its effect in this cycle: the protection trips and the mode follows */
    begin(true, true, MODE_RUN);
    inputs.sensors[SIGNAL_N2][SENSOR_OWN].value   = 110.0F;
    inputs.sensors[SIGNAL_N2][SENSOR_CROSS].value = 110.0F;
    step(2U);
    CHECK((outputs.ownData.mode == MODE_RUN) && !outputs.isOverspeedCoilOn);
    step(1U);
    CHECK((outputs.ownData.mode == MODE_ABORT) && outputs.isOverspeedCoilOn && !outputs.isFuelValveOpen);
    /* The selected N2 rejected the step of 17 %, so the protection used the raw samples */
    CHECK_NEAR(app.signals[SIGNAL_N2].value, 93.0F, 0.0F);
}

static void TC_APP_003(void)
{
    begin(true, true, MODE_RUN);
    inputs.isFuelValveOk = false;
    step(1U);
    CHECK((outputs.faults & 0x00800000U) != 0U);
    inputs.isFuelValveOk = true;
    step(1000U);
    CHECK((outputs.faults & 0x00800000U) != 0U);
    inputs.isMasterOn = false;
    inputs.crossData.isInControl = false;
    step(1U);
    CHECK((outputs.faults & 0x00800000U) != 0U);
    step(1U);
    CHECK((outputs.faults & 0x00800000U) == 0U);
    /* In MODE_OFF the fault is reported as long as it is present */
    inputs.isFuelValveOk = false;
    step(5U);
    CHECK((outputs.faults & 0x00800000U) != 0U);
    inputs.isFuelValveOk = true;
    step(1U);
    CHECK((outputs.faults & 0x00800000U) == 0U);
}

static void TC_APP_004(void)
{
    begin(true, true, MODE_RUN);
    step(1U);
    CHECK(outputs.faults == 0U);
    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        for (uint32_t i = 0U; i < SENSOR_COUNT; i++)
        {
            begin(true, true, MODE_RUN);
            inputs.sensors[s][i].isValid = false;
            step(5U);
            CHECK(outputs.faults == ((uint32_t)1U << ((2U * s) + i)));
        }
        begin(true, true, MODE_RUN);
        inputs.sensors[s][SENSOR_OWN].isValid   = false;
        inputs.sensors[s][SENSOR_CROSS].isValid = false;
        step(5U);
        CHECK(outputs.faults == (((uint32_t)3U << (2U * s)) | ((uint32_t)1U << (10U + s))));
        begin(true, true, MODE_RUN);
        app.signals[s].disagreement.isConfirmed = true;
        app.signals[s].disagreement.count       = 100U;
        step(1U);
        /* PS3 is lost while its sensors disagree */
        CHECK(outputs.faults == (((uint32_t)1U << (15U + s)) | ((s == SIGNAL_PS3) ? ((uint32_t)1U << 13U) : 0U)));
    }
    begin(true, true, MODE_RUN);
    inputs.isCrossDataValid = false;
    step(1U);
    CHECK(outputs.faults == 0x00200000U);
    begin(true, true, MODE_RUN);
    inputs.isPlatformOk = false;
    step(1U);
    CHECK(outputs.faults == 0x00400000U);
}

static void TC_APP_005(void)
{
    /* Bit 20: missing protection test, depending on the mode of the last cycle */
    static const engineMode_t modes[] = {MODE_OFF, MODE_TEST, MODE_CRANK, MODE_LIGHT, MODE_ACCEL, MODE_RUN, MODE_ABORT};

    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        begin(true, false, modes[i]);
        app.overspeed.isTestPassed = false;
        step(1U);
        CHECK(outputs.faults == ((i >= 2U) ? 0x00100000U : 0U));
        app.overspeed.isTestPassed = true;
        step(1U);
        CHECK(outputs.faults == 0U);
    }
    /* Together with a valve fault in the same cycle: both bits */
    begin(true, false, MODE_RUN);
    app.overspeed.isTestPassed = false;
    inputs.isFuelValveOk       = false;
    step(1U);
    CHECK(outputs.faults == 0x00900000U);
}

static void TC_APP_006(void)
{
    /* Standby follows the other channel */
    begin(false, false, MODE_ACCEL);
    inputs.crossData.mode     = MODE_LIGHT;
    inputs.crossData.fuelFlow = 40.0F;
    app.mode.ittAtLight       = 111.0F;
    step(1U);
    CHECK(outputs.ownData.mode == MODE_LIGHT);
    CHECK_NEAR(outputs.ownData.fuelFlow, 40.0F, 0.0F);
    CHECK_NEAR(app.mode.ittAtLight, 111.0F, 0.0F);
    inputs.crossData.mode = MODE_ACCEL;
    step(1U);
    CHECK_NEAR(app.mode.ittAtLight, 500.0F, 0.0F);
    inputs.crossData.mode        = MODE_ABORT;
    inputs.crossData.abortReason = ABORT_HOT;
    step(1U);
    CHECK((outputs.ownData.mode == MODE_ABORT) && (outputs.ownData.abortReason == ABORT_HOT));
    /* Not in control and FAILED: the own mode counts, the fuel flow still follows */
    begin(false, false, MODE_ACCEL);
    inputs.crossData.fuelFlow = 90.0F;
    inputs.isPlatformOk       = false;
    step(1U);
    CHECK((outputs.ownData.mode == MODE_ABORT) && (outputs.ownData.abortReason == ABORT_NO_CONTROL));
    CHECK_NEAR(outputs.ownData.fuelFlow, 90.0F, 0.0F);
}

static void TC_APP_007(void)
{
    /* CCDL data not valid: own mode and own fuel flow */
    begin(false, false, MODE_RUN);
    inputs.isCrossDataValid   = false;
    inputs.crossData.mode     = MODE_OFF;
    inputs.crossData.fuelFlow = 0.0F;
    step(3U);
    CHECK((outputs.ownData.mode == MODE_RUN) && !outputs.ownData.isInControl);
    CHECK_NEAR(outputs.ownData.fuelFlow, 374.0F, 0.0F);
    /* Data valid, but the other channel is not in control (it was restarted): B waits one cycle, but does not follow */
    begin(false, false, MODE_RUN);
    inputs.crossData = (channelData_t){HEALTH_GOOD, MODE_OFF, 0.0F, false, true, ABORT_NONE};
    step(1U);
    CHECK((outputs.ownData.mode == MODE_RUN) && !outputs.ownData.isInControl);
    CHECK_NEAR(outputs.ownData.fuelFlow, 374.0F, 0.0F);
}

static void TC_APP_008(void)
{
    /* The fuel flow belongs to the mode of the same cycle */
    begin(true, true, MODE_CRANK);
    setSensors(SIGNAL_ITT, 480.0F);
    step(1U);
    CHECK((outputs.ownData.mode == MODE_LIGHT) && outputs.isFuelValveOpen && outputs.isIgnitionOn && outputs.isStarterOn);
    CHECK_NEAR(outputs.fuelFlow, 40.0F, 0.0F);
    CHECK_NEAR(outputs.ownData.fuelFlow, 40.0F, 0.0F);
}

static void TC_APP_009(void)
{
    static const engineMode_t modes[] = {MODE_CRANK, MODE_LIGHT, MODE_ACCEL, MODE_RUN};

    /* No command from a channel in standby, whatever its mode is */
    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        begin(true, false, modes[i]);
        step(1U);
        CHECK(outputs.ownData.mode == modes[i]);
        CHECK(!outputs.isFuelValveOpen && !outputs.isIgnitionOn && !outputs.isStarterOn);
        CHECK_NEAR(outputs.fuelFlow, 0.0F, 0.0F);
    }
    begin(true, true, MODE_RUN);
    step(1U);
    CHECK(outputs.isFuelValveOpen && !outputs.isIgnitionOn && !outputs.isStarterOn);
    CHECK_NEAR(outputs.fuelFlow, 374.0F, 0.001F);
}

static void TC_APP_010(void)
{
    /* Overspeed coil of a channel in standby and of a failed channel */
    for (uint32_t i = 0U; i < 2U; i++)
    {
        begin(false, false, MODE_RUN);
        inputs.isPlatformOk                           = (i == 0U);
        inputs.sensors[SIGNAL_N1][SENSOR_OWN].value   = 108.0F;
        inputs.sensors[SIGNAL_N1][SENSOR_CROSS].value = 108.0F;
        step(2U);
        CHECK(!outputs.isOverspeedCoilOn);
        step(1U);
        CHECK(outputs.isOverspeedCoilOn && !outputs.ownData.isInControl);
    }
}

static void TC_APP_011(void)
{
    begin(true, true, MODE_RUN);
    inputs.sensors[SIGNAL_PS3][SENSOR_OWN].isValid = false;
    step(5U);
    CHECK((outputs.ownData.health == HEALTH_DEGRADED) && (outputs.ownData.mode == MODE_RUN));
    CHECK(outputs.ownData.isReceiving);
    CHECK(memcmp(&outputs.ownData.fuelFlow, &outputs.fuelFlow, sizeof(float32_t)) == 0);
    inputs.isCrossDataValid = false;
    step(1U);
    CHECK(outputs.ownData.isInControl && !outputs.ownData.isReceiving);
    /* The decision of this cycle is sent in this cycle */
    begin(true, false, MODE_OFF);
    inputs.crossData.isInControl = false;
    inputs.isCrossInControl      = false;
    step(1U);
    CHECK(app.ownData.isInControl && outputs.ownData.isInControl);
    /* Reason of the last abort */
    begin(true, true, MODE_RUN);
    step(1U);
    CHECK(outputs.ownData.abortReason == ABORT_NONE);
    setSensors(SIGNAL_N2, 49.0F);
    app.signals[SIGNAL_N2].sensors[SENSOR_OWN].lastSample   = 49.0F;
    app.signals[SIGNAL_N2].sensors[SENSOR_CROSS].lastSample = 49.0F;
    step(1U);
    CHECK(outputs.ownData.abortReason == ABORT_FLAMEOUT);
}

void testApp(void)
{
    static const testCase_t cases[] = {CASE(TC_APP_001), CASE(TC_APP_002), CASE(TC_APP_003), CASE(TC_APP_004),
                                       CASE(TC_APP_005), CASE(TC_APP_006), CASE(TC_APP_007), CASE(TC_APP_008),
                                       CASE(TC_APP_009), CASE(TC_APP_010), CASE(TC_APP_011)};

    testRun(cases, COUNT_OF(cases));
}
