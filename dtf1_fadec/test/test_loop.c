/**
 * @file  test_loop.c
 * @brief High-level tests of two channels in a closed loop with the engine model, with fault injection.
 */
#include "engine_model.h"
#include "test.h"

#define SECONDS(value) ((uint32_t)((value) * 100.0F))

static simulation_t sim;

static engineMode_t modeOf(uint32_t channel)
{
    return sim.outputs[channel].ownData.mode;
}

/* The engine runs and exactly one channel is in control */
static bool isRunning(void)
{
    const uint32_t active = simulationActiveChannel(&sim);

    return (active < 2U) && (modeOf(active) == MODE_RUN) && sim.engine.isBurning;
}

/* Runs until a condition of the engine speed is reached. Returns the time in seconds, 1000 if it is not reached */
static float32_t timeUntilN1(float32_t n1, bool isRising, uint32_t cyclesMax)
{
    for (uint32_t i = 1U; i <= cyclesMax; i++)
    {
        simulationRun(&sim, 1U);
        if (isRising ? (sim.engine.n1 >= n1) : (sim.engine.n1 <= n1))
        {
            return (float32_t)i / 100.0F;
        }
    }
    return 1000.0F;
}

static void setSensorFault(uint32_t signal, uint32_t channel, float32_t value)
{
    sim.faults.isSensorBad[signal][channel] = true;
    sim.faults.badValue[signal][channel]    = value;
}

/* Runs for some seconds after a fault. N1 stays within 1 % of the demand and the engine keeps running */
static void checkUndisturbed(float32_t demand, uint32_t changesMax)
{
    simulationRun(&sim, SECONDS(20.0F));
    CHECK(isRunning());
    CHECK((sim.statistics.n1Min >= (demand - 1.0F)) && (sim.statistics.n1Max <= (demand + 1.0F)));
    CHECK(sim.statistics.changes <= changesMax);
    CHECK((sim.statistics.noneRun <= 2U) && (sim.statistics.bothRun <= 3U));
}

static void TC_LOOP_001(void)
{
    /* Automatic start */
    uint32_t cycles = 0U;

    simulationInit(&sim);
    simulationRun(&sim, 200U);
    sim.isMasterOn = true;
    while ((modeOf(CHANNEL_A) != MODE_RUN) && (cycles < 9100U))
    {
        simulationRun(&sim, 1U);
        cycles++;
    }
    CHECK(isRunning() && (cycles < 9100U));
    CHECK(sim.statistics.ittMax < 600.0F);
    CHECK((modeOf(CHANNEL_B) == MODE_ACCEL) || (modeOf(CHANNEL_B) == MODE_RUN));
    testReport("start time from master switch ON to RUN", (float32_t)cycles / 100.0F, "s");
    testReport("largest ITT during the start", sim.statistics.ittMax, "degC");
    simulationRun(&sim, 1000U);
    CHECK_NEAR(sim.engine.n1, 28.0F, 0.5F);
    CHECK((sim.outputs[CHANNEL_A].faults == 0U) && (sim.outputs[CHANNEL_B].faults == 0U));
}

static void TC_LOOP_002(void)
{
    /* Steady state error over the whole lever range */
    static const float32_t points[][2] = {{0.0F, 28.0F}, {10.0F, 39.0F}, {20.0F, 50.0F}, {30.0F, 61.0F}, {40.0F, 72.0F},
                                          {50.0F, 80.0F}, {60.0F, 88.0F}, {69.0F, 94.0F}, {78.0F, 100.0F}};
    float32_t              errorMax = 0.0F;

    CHECK(simulationStartEngine(&sim, 0.0F));
    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        simulationMoveLever(&sim, points[i][0], 50U);
        simulationRun(&sim, SECONDS(15.0F));
        for (uint32_t n = 0U; n < 500U; n++)
        {
            simulationRun(&sim, 1U);
            errorMax = fmaxf(errorMax, fabsf(sim.engine.n1 - points[i][1]));
        }
        CHECK(isRunning());
    }
    CHECK(errorMax <= 0.5F);
    testReport("largest steady state error of N1", errorMax, "% N1");
}

static void TC_LOOP_003(void)
{
    /* Idle to take-off and back, lever moved in 0.5 s */
    float32_t time;

    CHECK(simulationStartEngine(&sim, 0.0F));
    simulationMoveLever(&sim, 78.0F, 50U);
    time = 0.5F + timeUntilN1(98.0F, true, 1000U);
    CHECK(time <= 5.0F);
    testReport("N1 from 28 % to 98 %", time, "s");
    simulationRun(&sim, SECONDS(20.0F));
    CHECK(sim.statistics.n1Max <= 101.0F);
    testReport("largest N1 after the acceleration", sim.statistics.n1Max, "%");
    testReport("largest N2 during the acceleration", sim.statistics.n2Max, "%");
    testReport("largest ITT during the acceleration", sim.statistics.ittMax, "degC");
    CHECK(sim.statistics.n2Max <= 102.0F);
    CHECK(sim.statistics.ittMax <= 885.0F);
    simulationClearStatistics(&sim);
    simulationMoveLever(&sim, 0.0F, 50U);
    time = 0.5F + timeUntilN1(30.0F, false, 1000U);
    testReport("N1 from 100 % to 30 %", time, "s");
    simulationRun(&sim, SECONDS(20.0F));
    CHECK(sim.statistics.n1Min >= 27.0F);
    testReport("smallest N1 after the deceleration", sim.statistics.n1Min, "%");
    CHECK(isRunning());
}

static void TC_LOOP_004(void)
{
    /* The engine gives less N1 for the same N2: the N2 limit is reached before the N1 demand */
    CHECK(simulationStartEngine(&sim, 0.0F));
    sim.faults.n1Factor = 0.95F;
    simulationMoveLever(&sim, 78.0F, 50U);
    simulationRun(&sim, SECONDS(15.0F));
    CHECK(sim.statistics.n2Max <= 102.0F);
    testReport("largest N2 with N2 limit", sim.statistics.n2Max, "%");
    simulationClearStatistics(&sim);
    simulationRun(&sim, SECONDS(10.0F));
    CHECK((sim.statistics.n2Max <= 101.0F) && (sim.engine.n2 >= 100.3F));
    CHECK((sim.engine.n1 < 99.0F) && isRunning());
    testReport("steady N2 at the limit", sim.engine.n2, "%");
}

static void TC_LOOP_005(void)
{
    /* Worn engine: 60 degC hotter */
    CHECK(simulationStartEngine(&sim, 0.0F));
    sim.faults.ittOffset = 60.0F;
    simulationMoveLever(&sim, 78.0F, 50U);
    simulationRun(&sim, SECONDS(20.0F));
    CHECK(sim.statistics.ittMax <= 885.0F);
    testReport("largest ITT with ITT limit", sim.statistics.ittMax, "degC");
    simulationClearStatistics(&sim);
    simulationRun(&sim, SECONDS(10.0F));
    CHECK((sim.statistics.ittMax <= 860.0F) && (sim.engine.itt >= 853.0F));
    CHECK((sim.engine.n1 < 99.0F) && isRunning());
    testReport("steady ITT at the limit", sim.engine.itt, "degC");
}

static void TC_LOOP_006(void)
{
    /* Ratio of fuel flow and PS3 during fast lever movements. Without noise, to compare with the exact limits */
    uint32_t cyclesAtLimit = 0U;

    CHECK(simulationStartEngine(&sim, 0.0F));
    sim.faults.noise = 0.0F;
    simulationRun(&sim, 100U);
    simulationClearStatistics(&sim);
    for (uint32_t i = 0U; i < 10U; i++)
    {
        simulationMoveLever(&sim, ((i % 2U) == 0U) ? 78.0F : 5.0F, 30U);
        for (uint32_t n = 0U; n < 250U; n++)
        {
            simulationRun(&sim, 1U);
            CHECK(sim.outputs[CHANNEL_A].fuelFlow >= (0.0999F * sim.engine.ps3));
            cyclesAtLimit += (sim.outputs[CHANNEL_A].fuelFlow >= (0.339F * sim.engine.ps3)) ? 1U : 0U;
        }
    }
    CHECK(sim.statistics.ratioMax <= 1.0001F);
    CHECK(cyclesAtLimit > 50U);
    testReport("largest ratio of fuel flow and its limit", sim.statistics.ratioMax, "");
    CHECK(isRunning());
}

static void TC_LOOP_007(void)
{
    /* Every single sensor of both channels: no signal, smallest value, largest value, constant value near the real one */
    static const float32_t extremes[SIGNAL_COUNT][3] = {{0.0F, 130.0F, 85.5F}, {0.0F, 130.0F, 91.0F}, {-60.0F, 1200.0F, 690.0F},
                                                        {10.0F, 2500.0F, 1600.0F}, {-2.0F, 82.0F, 62.0F}};
    float32_t              deviation = 0.0F;

    for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
    {
        for (uint32_t c = 0U; c < 2U; c++)
        {
            for (uint32_t i = 0U; i < 4U; i++)
            {
                CHECK(simulationStartEngine(&sim, 60.0F));
                setSensorFault(s, c, (i == 3U) ? NAN : extremes[s][i]);
                checkUndisturbed(88.0F, 1U);
                deviation = fmaxf(deviation, fmaxf(sim.statistics.n1Max - 88.0F, 88.0F - sim.statistics.n1Min));
            }
        }
    }
    testReport("largest deviation of N1 after a single sensor fault", deviation, "% N1");
}

static void TC_LOOP_008(void)
{
    /* Channel without power, faulty platform, faulty valve driver, restart: each for both channels */
    for (uint32_t c = 0U; c < 2U; c++)
    {
        CHECK(simulationStartEngine(&sim, 60.0F));
        sim.faults.isChannelDead[c] = true;
        checkUndisturbed(88.0F, 1U);
        CHECK(simulationActiveChannel(&sim) == (1U - c));
        CHECK(simulationStartEngine(&sim, 60.0F));
        sim.faults.isPlatformFaulty[c] = true;
        checkUndisturbed(88.0F, 1U);
        CHECK(simulationActiveChannel(&sim) == (1U - c));
        CHECK(simulationStartEngine(&sim, 60.0F));
        sim.faults.isValveDriverFaulty[c] = true;
        checkUndisturbed(88.0F, 1U);
        CHECK(simulationActiveChannel(&sim) == CHANNEL_B - ((c == 0U) ? 0U : 1U));
        CHECK(simulationStartEngine(&sim, 60.0F));
        simulationResetChannel(&sim, c);
        checkUndisturbed(88.0F, 1U);
        CHECK(modeOf(c) == MODE_RUN);
        CHECK(simulationActiveChannel(&sim) == CHANNEL_B - ((c == 0U) ? 0U : 1U));
    }
}

static void TC_LOOP_009(void)
{
    /* CCDL: both directions, only one direction. No change of the channel. Then the channel in control fails */
    for (uint32_t i = 1U; i <= 3U; i++)
    {
        CHECK(simulationStartEngine(&sim, 60.0F));
        sim.faults.isLinkBroken[CHANNEL_A] = (i & 1U) != 0U;
        sim.faults.isLinkBroken[CHANNEL_B] = (i & 2U) != 0U;
        checkUndisturbed(88.0F, 0U);
        CHECK(simulationActiveChannel(&sim) == CHANNEL_A);
        sim.faults.isPlatformFaulty[CHANNEL_A] = true;
        checkUndisturbed(88.0F, 1U);
        CHECK(simulationActiveChannel(&sim) == CHANNEL_B);
    }
}

static void TC_LOOP_010(void)
{
    /* Channel A receives nothing and gets worse than B: never both channels in control for more than 3 cycles */
    CHECK(simulationStartEngine(&sim, 60.0F));
    sim.faults.isLinkBroken[CHANNEL_A] = true;
    setSensorFault(SIGNAL_TLA, CHANNEL_A, NAN);
    simulationRun(&sim, SECONDS(20.0F));
    CHECK(isRunning());
    CHECK((sim.statistics.bothRun <= 3U) && (sim.statistics.noneRun <= 2U));
    testReport("longest time with both channels in control", (float32_t)sim.statistics.bothRun * 10.0F, "ms");
}

static void TC_LOOP_011(void)
{
    /* The fuel valve does not move for either channel: one change of the channel, not more */
    CHECK(simulationStartEngine(&sim, 60.0F));
    sim.faults.isValveDriverFaulty[CHANNEL_A] = true;
    sim.faults.isValveDriverFaulty[CHANNEL_B] = true;
    simulationRun(&sim, SECONDS(60.0F));
    CHECK(sim.statistics.changes == 1U);
    CHECK(isRunning());
}

static void TC_LOOP_012(void)
{
    /* Both sensors of N1 or of N2 lost, during steady running and during an acceleration */
    static const float32_t values[] = {NAN, 0.0F};

    for (uint32_t i = 0U; i < 8U; i++)
    {
        const uint32_t signal = i % 2U;
        const bool     isFast = (i >= 4U);
        float32_t      fuelBefore;
        uint32_t       cycles = 0U;

        CHECK(simulationStartEngine(&sim, isFast ? 0.0F : 60.0F));
        if (isFast)
        {
            simulationMoveLever(&sim, 78.0F, 50U);
            simulationRun(&sim, 100U);
        }
        simulationClearStatistics(&sim);
        fuelBefore = sim.engine.fuelFlow;
        setSensorFault(signal, CHANNEL_A, values[(i / 2U) % 2U]);
        setSensorFault(signal, CHANNEL_B, values[(i / 2U) % 2U]);
        while ((sim.engine.fuelFlow > 0.0F) && (cycles < 100U))
        {
            simulationRun(&sim, 1U);
            cycles++;
        }
        CHECK(cycles <= 15U);
        if (!isFast)
        {
            CHECK(sim.statistics.fuelMax <= (fuelBefore + 0.1F));
        }
        if (i == 0U)
        {
            testReport("time from the loss of N1 to fuel off", (float32_t)cycles * 10.0F, "ms");
        }
        /* The sensors come back, the engine stays off */
        sim.faults.isSensorBad[signal][CHANNEL_A] = false;
        sim.faults.isSensorBad[signal][CHANNEL_B] = false;
        simulationRun(&sim, SECONDS(60.0F));
        CHECK((modeOf(CHANNEL_A) == MODE_ABORT) && (modeOf(CHANNEL_B) == MODE_ABORT));
        CHECK((sim.outputs[0].ownData.abortReason == ABORT_NO_CONTROL) && !sim.engine.isBurning);
    }
}

static void TC_LOOP_013(void)
{
    /* ITT lost at take-off: N1 falls to 85 % */
    CHECK(simulationStartEngine(&sim, 78.0F));
    setSensorFault(SIGNAL_ITT, CHANNEL_A, NAN);
    setSensorFault(SIGNAL_ITT, CHANNEL_B, NAN);
    simulationRun(&sim, SECONDS(20.0F));
    CHECK(isRunning());
    CHECK_NEAR(sim.engine.n1, 85.0F, 0.5F);
}

static void TC_LOOP_014(void)
{
    /* PS3 lost: slower acceleration, but still full control of the thrust */
    float32_t time;

    CHECK(simulationStartEngine(&sim, 0.0F));
    setSensorFault(SIGNAL_PS3, CHANNEL_A, NAN);
    setSensorFault(SIGNAL_PS3, CHANNEL_B, NAN);
    simulationRun(&sim, SECONDS(1.0F));
    simulationClearStatistics(&sim);
    simulationMoveLever(&sim, 78.0F, 50U);
    time = 0.5F + timeUntilN1(98.0F, true, 3000U);
    CHECK(time <= 30.0F);
    CHECK(sim.statistics.ratioMax <= 0.9F);
    testReport("N1 from 28 % to 98 % without PS3", time, "s");
    testReport("largest ratio of fuel flow and its limit without PS3", sim.statistics.ratioMax, "");
    simulationRun(&sim, SECONDS(10.0F));
    CHECK_NEAR(sim.engine.n1, 100.0F, 0.5F);
    simulationMoveLever(&sim, 0.0F, 50U);
    simulationRun(&sim, SECONDS(20.0F));
    CHECK(isRunning());
    CHECK_NEAR(sim.engine.n1, 28.0F, 0.5F);
}

static void TC_LOOP_015(void)
{
    /* Lever lost at take-off: idle */
    CHECK(simulationStartEngine(&sim, 78.0F));
    setSensorFault(SIGNAL_TLA, CHANNEL_A, NAN);
    setSensorFault(SIGNAL_TLA, CHANNEL_B, NAN);
    simulationRun(&sim, SECONDS(20.0F));
    CHECK(isRunning());
    CHECK_NEAR(sim.engine.n1, 28.0F, 0.5F);
}

static void TC_LOOP_016(void)
{
    /* Master switch OFF at any time: no fuel after 50 ms */
    static const uint32_t cyclesAfterOn[] = {10U, 200U, 500U, 1000U, 4000U};
    uint32_t              cyclesMax = 0U;

    for (uint32_t i = 0U; i < COUNT_OF(cyclesAfterOn); i++)
    {
        uint32_t cycles = 0U;

        simulationInit(&sim);
        simulationRun(&sim, 200U);
        sim.isMasterOn = true;
        simulationRun(&sim, cyclesAfterOn[i]);
        sim.isMasterOn = false;
        do
        {
            simulationRun(&sim, 1U);
            cycles++;
        } while ((sim.engine.fuelFlow > 0.0F) && (cycles < 100U));
        cyclesMax = (cycles > cyclesMax) ? cycles : cyclesMax;
        simulationRun(&sim, SECONDS(5.0F));
        CHECK(!sim.engine.isBurning && (modeOf(CHANNEL_A) == MODE_OFF) && (modeOf(CHANNEL_B) == MODE_OFF));
    }
    CHECK(cyclesMax <= 5U);
    testReport("cycles from master switch OFF to fuel off", (float32_t)cyclesMax, "");
}

static void TC_LOOP_017(void)
{
    /* The fuel valve runs fully open: the protection stops the engine below the burst speed of 115 % */
    for (uint32_t i = 0U; i < 3U; i++)
    {
        CHECK(simulationStartEngine(&sim, 78.0F));
        /* The protection works with one channel, too, and with one speed sensor without signal */
        sim.faults.isChannelDead[CHANNEL_A] = (i == 1U);
        if (i == 2U)
        {
            setSensorFault(SIGNAL_N1, CHANNEL_A, 0.0F);
        }
        simulationRun(&sim, 100U);
        sim.faults.isValveStuckOpen = true;
        simulationRun(&sim, SECONDS(20.0F));
        CHECK((sim.statistics.n1Max < 115.0F) && (sim.statistics.n2Max < 115.0F));
        CHECK(!sim.engine.isBurning && (modeOf(CHANNEL_B) == MODE_ABORT));
        testReport("largest N1 with a runaway fuel valve", sim.statistics.n1Max, "%");
        testReport("largest N2 with a runaway fuel valve", sim.statistics.n2Max, "%");
    }
}

static void TC_LOOP_018(void)
{
    /* Engine blocked, no light-off, hung start, hot start. Afterwards a normal start is possible */
    static const abortReason_t reasons[] = {ABORT_CRANK, ABORT_LIGHT, ABORT_HUNG, ABORT_HOT};

    for (uint32_t i = 0U; i < 4U; i++)
    {
        simulationInit(&sim);
        simulationRun(&sim, 200U);
        sim.faults.drag                 = (i == 0U) ? 2.0F : 0.0F;
        sim.faults.isLightOffImpossible = (i == 1U);
        sim.faults.ittOffset            = (i == 3U) ? 250.0F : 0.0F;
        sim.isMasterOn                  = true;
        for (uint32_t n = 0U; n < 9100U; n++)
        {
            simulationRun(&sim, 1U);
            if ((i == 2U) && (modeOf(CHANNEL_A) == MODE_ACCEL))
            {
                sim.faults.drag = 2.0F;
            }
        }
        CHECK((modeOf(CHANNEL_A) == MODE_ABORT) && (sim.outputs[CHANNEL_A].ownData.abortReason == reasons[i]));
        CHECK(!sim.engine.isBurning && !sim.outputs[CHANNEL_A].isStarterOn);
        if (i == 3U)
        {
            testReport("largest ITT during the hot start", sim.statistics.ittMax, "degC");
        }
        simulationRun(&sim, SECONDS(60.0F));
        /* Both channels report the same reason */
        CHECK((modeOf(CHANNEL_A) == MODE_ABORT) && (modeOf(CHANNEL_B) == MODE_ABORT));
        CHECK(sim.outputs[CHANNEL_B].ownData.abortReason == reasons[i]);
        sim.faults.isLightOffImpossible = false;
        sim.faults.drag                 = 0.0F;
        sim.faults.ittOffset            = 0.0F;
        sim.isMasterOn                  = false;
        simulationRun(&sim, SECONDS(30.0F));
        sim.isMasterOn = true;
        simulationRun(&sim, 9100U);
        CHECK(isRunning());
        CHECK((sim.outputs[CHANNEL_A].ownData.abortReason == ABORT_NONE) && (sim.outputs[CHANNEL_B].ownData.abortReason == ABORT_NONE));
    }
}

static void TC_LOOP_019(void)
{
    /* Both sensors of a signal are disturbed for 100 ms while the lever moves: normal control comes back */
    for (uint32_t i = 0U; i < 3U; i++)
    {
        const uint32_t signal = SIGNAL_ITT + i;

        CHECK(simulationStartEngine(&sim, 60.0F));
        setSensorFault(signal, CHANNEL_A, NAN);
        setSensorFault(signal, CHANNEL_B, NAN);
        simulationMoveLever(&sim, 30.0F, 10U);
        sim.faults.isSensorBad[signal][CHANNEL_A] = false;
        sim.faults.isSensorBad[signal][CHANNEL_B] = false;
        simulationRun(&sim, SECONDS(15.0F));
        CHECK(isRunning() && (sim.outputs[CHANNEL_A].faults == 0U));
        CHECK_NEAR(sim.engine.n1, 61.0F, 0.5F);
        simulationMoveLever(&sim, 78.0F, 50U);
        simulationRun(&sim, SECONDS(15.0F));
        CHECK_NEAR(sim.engine.n1, 100.0F, 0.5F);
    }
}

static void TC_LOOP_020(void)
{
    /* Surge: PS3 breaks down to 60 % for 0.2 s in both sensors, the lever is pulled back and pushed again */
    CHECK(simulationStartEngine(&sim, 78.0F));
    sim.faults.ps3Factor = 0.6F;
    simulationRun(&sim, 20U);
    sim.faults.ps3Factor = 1.0F;
    simulationMoveLever(&sim, 30.0F, 50U);
    simulationRun(&sim, SECONDS(10.0F));
    CHECK_NEAR(sim.engine.n1, 61.0F, 0.5F);
    simulationMoveLever(&sim, 78.0F, 50U);
    simulationRun(&sim, SECONDS(15.0F));
    CHECK(isRunning());
    CHECK_NEAR(sim.engine.n1, 100.0F, 0.5F);
}

static void TC_LOOP_021(void)
{
    /* N1 sensor stuck at 50 %. The engine runs at 50 % for 20 s, then it goes to idle: the stuck sensor must not come back */
    for (uint32_t c = 0U; c < 2U; c++)
    {
        CHECK(simulationStartEngine(&sim, 60.0F));
        setSensorFault(SIGNAL_N1, c, 50.0F);
        simulationMoveLever(&sim, 20.0F, 50U);
        simulationRun(&sim, SECONDS(20.0F));
        CHECK_NEAR(sim.engine.n1, 50.0F, 0.5F);
        simulationMoveLever(&sim, 0.0F, 50U);
        simulationRun(&sim, SECONDS(20.0F));
        CHECK(isRunning());
        CHECK_NEAR(sim.engine.n1, 28.0F, 0.5F);
    }
}

static void TC_LOOP_022(void)
{
    /* One channel alone starts and controls the engine. The other one gets power later and does not take over */
    for (uint32_t c = 0U; c < 2U; c++)
    {
        simulationInit(&sim);
        sim.faults.isChannelDead[1U - c] = true;
        simulationRun(&sim, 200U);
        sim.isMasterOn = true;
        simulationRun(&sim, 4000U);
        CHECK(isRunning() && (simulationActiveChannel(&sim) == c));
        sim.faults.isChannelDead[1U - c] = false;
        simulationResetChannel(&sim, 1U - c);
        simulationClearStatistics(&sim);
        simulationRun(&sim, SECONDS(20.0F));
        CHECK(isRunning() && (simulationActiveChannel(&sim) == c) && (sim.statistics.changes == 0U));
        CHECK(modeOf(1U - c) == MODE_RUN);
    }
}

static void TC_LOOP_023(void)
{
    /* The channel in control fails in each phase of the start: the other one completes the start */
    static const engineMode_t modes[] = {MODE_TEST, MODE_CRANK, MODE_LIGHT, MODE_ACCEL};

    for (uint32_t i = 0U; i < COUNT_OF(modes); i++)
    {
        simulationInit(&sim);
        simulationRun(&sim, 200U);
        sim.isMasterOn = true;
        for (uint32_t n = 0U; (n < 3000U) && (modeOf(CHANNEL_A) != modes[i]); n++)
        {
            simulationRun(&sim, 1U);
        }
        simulationRun(&sim, 5U);
        CHECK(modeOf(CHANNEL_A) == modes[i]);
        sim.faults.isPlatformFaulty[CHANNEL_A] = true;
        simulationRun(&sim, 5000U);
        CHECK(isRunning() && (simulationActiveChannel(&sim) == CHANNEL_B));
        CHECK(sim.statistics.ittMax < 600.0F);
    }
}

static void TC_LOOP_024(void)
{
    /* CCDL lost before and during the start */
    for (uint32_t i = 0U; i < 2U; i++)
    {
        simulationInit(&sim);
        sim.faults.isLinkBroken[0] = (i == 0U);
        sim.faults.isLinkBroken[1] = (i == 0U);
        simulationRun(&sim, 200U);
        sim.isMasterOn = true;
        simulationRun(&sim, 20U);
        sim.faults.isLinkBroken[0] = true;
        sim.faults.isLinkBroken[1] = true;
        simulationRun(&sim, 5000U);
        CHECK(isRunning() && (simulationActiveChannel(&sim) == CHANNEL_A));
        CHECK(sim.statistics.bothRun <= 3U);
        CHECK(modeOf(CHANNEL_B) != MODE_ABORT);
    }
}

static void TC_LOOP_025(void)
{
    /* Two faults, no requirement beyond "safe": CCDL lost, large lever movement, then the channel in control fails */
    static const float32_t levers[][2] = {{78.0F, 0.0F}, {0.0F, 78.0F}};

    for (uint32_t i = 0U; i < 2U; i++)
    {
        CHECK(simulationStartEngine(&sim, levers[i][0]));
        sim.faults.isLinkBroken[0] = true;
        sim.faults.isLinkBroken[1] = true;
        simulationMoveLever(&sim, levers[i][1], 50U);
        simulationRun(&sim, SECONDS(15.0F));
        sim.faults.isChannelDead[CHANNEL_A] = true;
        simulationClearStatistics(&sim);
        simulationRun(&sim, SECONDS(15.0F));
        CHECK(isRunning() && (simulationActiveChannel(&sim) == CHANNEL_B));
        CHECK(sim.statistics.n1Max < 107.0F);
        testReport("smallest N1 after the change of the channel", sim.statistics.n1Min, "%");
        testReport("largest N1 after the change of the channel", sim.statistics.n1Max, "%");
    }
}

/* Pseudo random number 0 .. count - 1 */
static uint32_t draw(uint32_t count)
{
    static uint32_t state = 20261230U;

    state = (state * 1103515245U) + 12345U;
    return (state >> 16U) % count;
}

/* N1 demand, table F-2 of the SRD */
static float32_t demandOf(float32_t tla)
{
    static const float32_t points[][2] = {{0.0F, 28.0F}, {20.0F, 50.0F}, {40.0F, 72.0F}, {60.0F, 88.0F}, {78.0F, 100.0F}};
    uint32_t               i           = 1U;

    while ((i < (COUNT_OF(points) - 1U)) && (tla > points[i][0]))
    {
        i++;
    }
    return points[i - 1U][1]
           + ((points[i][1] - points[i - 1U][1]) * (tla - points[i - 1U][0]) / (points[i][0] - points[i - 1U][0]));
}

/* Engine at a random lever position with a random lever movement a random time ago */
static void startRandom(void)
{
    float32_t tla    = (float32_t)draw(79U);
    uint32_t  cycles;

    CHECK(simulationStartEngine(&sim, tla));
    tla    = (float32_t)draw(79U);
    cycles = 20U + draw(200U);
    simulationMoveLever(&sim, tla, cycles);
    simulationRun(&sim, draw(400U));
}

static void TC_LOOP_026(void)
{
    /* Random single faults that the software can detect: the engine keeps running, N1 is right again after 20 s */
    float32_t deviation = 0.0F;

    for (uint32_t i = 0U; i < 60U; i++)
    {
        const uint32_t channel = draw(2U);
        const uint32_t kind    = draw(9U);
        const uint32_t cycles  = 20U + draw(200U);
        const float32_t tla    = (float32_t)draw(79U);

        startRandom();
        if (kind < SIGNAL_COUNT)
        {
            static const float32_t outOfRange[] = {-1.0F, 131.0F, 1201.0F, 9.0F, 83.0F};

            setSensorFault(kind, channel, (draw(2U) == 0U) ? NAN : outOfRange[kind]);
        }
        else if (kind == 5U)
        {
            sim.faults.isChannelDead[channel] = true;
        }
        else if (kind == 6U)
        {
            sim.faults.isPlatformFaulty[channel] = true;
        }
        else if (kind == 7U)
        {
            sim.faults.isLinkBroken[channel] = true;
        }
        else
        {
            sim.faults.isValveDriverFaulty[channel] = true;
        }
        simulationMoveLever(&sim, tla, cycles);
        simulationRun(&sim, SECONDS(20.0F));
        CHECK(isRunning());
        CHECK((sim.statistics.bothRun <= 3U) && (sim.statistics.noneRun <= 2U) && (sim.statistics.changes <= 1U));
        CHECK((sim.statistics.n1Max <= 101.0F) && (sim.statistics.n2Max <= 102.0F));
        deviation = fmaxf(deviation, fabsf(sim.engine.n1 - demandOf(tla)));
    }
    CHECK(deviation <= 1.0F);
    testReport("largest deviation of N1 after random detectable faults", deviation, "% N1");
}

static void TC_LOOP_027(void)
{
    /* One sensor stays at its last value or drifts away, both inside of the range. The lever moves at the same time */
    static const float32_t drift[SIGNAL_COUNT]     = {0.02F, 0.02F, 0.2F, 2.0F, 0.02F};
    static const float32_t limits[SIGNAL_COUNT][2] = {{0.0F, 130.0F}, {0.0F, 130.0F}, {-60.0F, 1200.0F}, {10.0F, 2500.0F}, {-2.0F, 82.0F}};
    float32_t              above = 0.0F;
    float32_t              n1Min = 100.0F;

    for (uint32_t i = 0U; i < (3U * 4U * SIGNAL_COUNT); i++)
    {
        const uint32_t  signal  = i % SIGNAL_COUNT;
        const uint32_t  channel = draw(2U);
        const float32_t rate    = drift[signal] * ((float32_t)((i / SIGNAL_COUNT) % 3U) - 1.0F); /* Down, constant, up */
        const float32_t tla     = (float32_t)draw(79U);
        float32_t       start;
        float32_t       value;

        startRandom();
        start = sim.tla;
        value = sim.inputs[channel].sensors[signal][SENSOR_OWN].value;
        for (uint32_t n = 1U; n <= 6000U; n++)
        {
            value = fminf(fmaxf(value + rate, limits[signal][0]), limits[signal][1]);
            setSensorFault(signal, channel, value);
            sim.tla = (n <= 100U) ? (start + ((tla - start) * (float32_t)n / 100.0F)) : tla;
            simulationRun(&sim, 1U);
            if (n == 2000U)
            {
                /* The lever movement is over */
                simulationClearStatistics(&sim);
            }
        }
        CHECK(isRunning());
        above = fmaxf(above, sim.statistics.n1Max - demandOf(tla));
        n1Min = fminf(n1Min, sim.statistics.n1Min);
    }
    CHECK(above <= 2.0F);
    CHECK(n1Min >= 20.0F);
    testReport("largest N1 above the demand with a sensor that is wrong inside of its range", above, "% N1");
    testReport("smallest N1 with a sensor that is wrong inside of its range", n1Min, "%");
}

static void TC_LOOP_028(void)
{
    /* One PS3 sensor frozen at idle: the engine still reaches its full thrust */
    for (uint32_t c = 0U; c < 2U; c++)
    {
        CHECK(simulationStartEngine(&sim, 0.0F));
        setSensorFault(SIGNAL_PS3, c, sim.engine.ps3);
        simulationMoveLever(&sim, 78.0F, 50U);
        CHECK(timeUntilN1(98.0F, true, 3000U) <= 30.0F);
        CHECK(sim.statistics.ratioMax <= 1.02F);
        CHECK(isRunning());
    }
}

static void TC_LOOP_029(void)
{
    /* Twice the largest sensor noise: no fault, small error at idle, at cruise and at take-off */
    static const float32_t points[][2] = {{0.0F, 28.0F}, {40.0F, 72.0F}, {78.0F, 100.0F}};
    float32_t              errorMax    = 0.0F;

    for (uint32_t i = 0U; i < COUNT_OF(points); i++)
    {
        CHECK(simulationStartEngine(&sim, points[i][0]));
        sim.faults.noise = 2.0F;
        simulationRun(&sim, SECONDS(10.0F));
        for (uint32_t n = 0U; n < 3000U; n++)
        {
            simulationRun(&sim, 1U);
            errorMax = fmaxf(errorMax, fabsf(sim.engine.n1 - points[i][1]));
        }
        CHECK((sim.outputs[CHANNEL_A].faults == 0U) && (sim.outputs[CHANNEL_B].faults == 0U));
        CHECK(isRunning() && (sim.statistics.changes == 0U));
    }
    CHECK(errorMax <= 0.5F);
    testReport("largest error of N1 with twice the largest sensor noise", errorMax, "% N1");
}

static void TC_LOOP_030(void)
{
    /* The engine hangs at different speeds during ACCEL: every command goes on once and off once */
    for (uint32_t i = 0U; i < 8U; i++)
    {
        simulationInit(&sim);
        simulationRun(&sim, 200U);
        sim.isMasterOn = true;
        for (uint32_t n = 0U; n < 9100U; n++)
        {
            if (modeOf(CHANNEL_A) == MODE_ACCEL)
            {
                sim.faults.drag = 1.6F + (0.2F * (float32_t)i);
            }
            simulationRun(&sim, 1U);
        }
        CHECK((modeOf(CHANNEL_A) == MODE_ABORT) && (sim.outputs[CHANNEL_A].ownData.abortReason == ABORT_HUNG));
        CHECK(sim.statistics.commandChanges == 2U);
    }
}

/* Master switch OFF for the given time, then ON */
static void switchOff(uint32_t cycles)
{
    sim.isMasterOn = false;
    simulationRun(&sim, cycles);
    sim.isMasterOn = true;
    simulationRun(&sim, 1U);
}

/* Runs until the start has ended. Returns false if it is given up or if the starter engages above its largest speed */
static bool isRestarted(uint32_t *longest)
{
    bool     isEngagedLate = false;
    bool     wasStarterOn  = false;
    uint32_t cycles;

    for (cycles = 0U; (cycles < SECONDS(25.0F)) && (modeOf(CHANNEL_A) != MODE_RUN) && (modeOf(CHANNEL_A) != MODE_ABORT); cycles++)
    {
        const bool isStarterOn = sim.outputs[CHANNEL_A].isStarterOn;

        isEngagedLate = isEngagedLate || (isStarterOn && !wasStarterOn && (sim.engine.n2 > 50.0F));
        wasStarterOn  = isStarterOn;
        simulationRun(&sim, 1U);
    }
    *longest = (cycles > *longest) ? cycles : *longest;
    return (modeOf(CHANNEL_A) == MODE_RUN) && !isEngagedLate;
}

static void TC_LOOP_031(void)
{
    /* The engine is still hot or fast when the master switch is ON: the start waits, then it succeeds */
    static const float32_t levers[]      = {0.0F, 20.0F, 40.0F, 60.0F, 78.0F};
    static const uint32_t  offCycles[]   = {1U, 50U, 100U, 200U, 300U, 500U, 1000U};
    static const uint32_t  startCycles[] = {200U, 1000U, 1700U};
    uint32_t               longest       = 0U;

    for (uint32_t i = 0U; i < COUNT_OF(levers); i++)
    {
        /* The running engine is switched off and on again */
        for (uint32_t k = 0U; k < COUNT_OF(offCycles); k++)
        {
            (void)simulationStartEngine(&sim, levers[i]);
            switchOff(offCycles[k]);
            CHECK(isRestarted(&longest));
        }
        /* Both channels restart together */
        (void)simulationStartEngine(&sim, levers[i]);
        simulationResetChannel(&sim, CHANNEL_A);
        simulationResetChannel(&sim, CHANNEL_B);
        simulationRun(&sim, 1U);
        CHECK(isRestarted(&longest));
    }
    /* A start is interrupted */
    for (uint32_t i = 0U; i < COUNT_OF(startCycles); i++)
    {
        for (uint32_t k = 0U; k < COUNT_OF(offCycles); k++)
        {
            simulationInit(&sim);
            simulationRun(&sim, 200U);
            sim.isMasterOn = true;
            simulationRun(&sim, startCycles[i]);
            switchOff(offCycles[k]);
            CHECK(isRestarted(&longest));
        }
    }
    testReport("longest time from master switch ON to RUN with a hot or fast engine", (float32_t)longest / 100.0F, "s");
}

static void TC_LOOP_032(void)
{
    /* First a sensor of one channel is faulty, then the valve driver of the other one. The channel with the faulty sensor gets its sample
     * over the CCDL and takes over, the thrust still follows the lever */
    for (uint32_t i = 0U; i < (2U * SIGNAL_COUNT); i++)
    {
        const uint32_t channel = i % 2U;

        CHECK(simulationStartEngine(&sim, 60.0F));
        setSensorFault(i / 2U, channel, NAN);
        simulationRun(&sim, SECONDS(5.0F));
        CHECK(simulationActiveChannel(&sim) == (1U - channel));
        simulationClearStatistics(&sim);
        sim.faults.isValveDriverFaulty[1U - channel] = true;
        checkUndisturbed(88.0F, 1U);
        CHECK(simulationActiveChannel(&sim) == channel);
        simulationMoveLever(&sim, 20.0F, 50U);
        simulationRun(&sim, SECONDS(20.0F));
        CHECK_NEAR(sim.engine.n1, 50.0F, 1.0F);
        CHECK(isRunning());
    }
}

void testLoop(void)
{
    static const testCase_t cases[] = {
        CASE(TC_LOOP_001), CASE(TC_LOOP_002), CASE(TC_LOOP_003), CASE(TC_LOOP_004), CASE(TC_LOOP_005), CASE(TC_LOOP_006),
        CASE(TC_LOOP_007), CASE(TC_LOOP_008), CASE(TC_LOOP_009), CASE(TC_LOOP_010), CASE(TC_LOOP_011), CASE(TC_LOOP_012),
        CASE(TC_LOOP_013), CASE(TC_LOOP_014), CASE(TC_LOOP_015), CASE(TC_LOOP_016), CASE(TC_LOOP_017), CASE(TC_LOOP_018),
        CASE(TC_LOOP_019), CASE(TC_LOOP_020), CASE(TC_LOOP_021), CASE(TC_LOOP_022), CASE(TC_LOOP_023), CASE(TC_LOOP_024),
        CASE(TC_LOOP_025), CASE(TC_LOOP_026), CASE(TC_LOOP_027),
        CASE(TC_LOOP_028), CASE(TC_LOOP_029), CASE(TC_LOOP_030), CASE(TC_LOOP_031),
        CASE(TC_LOOP_032)};

    testRun(cases, COUNT_OF(cases));
}
