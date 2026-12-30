/**
 * @file  fault_campaign.c
 * @brief Many closed loop runs with random faults and with engines that differ from the nominal one.
 *
 * The HLR tests TC-LOOP-003, 007, 008, 023, 026 and 027 hold a small part of these runs. This program shows that their results
 * do not depend on the few chosen points. It supports HLR-FUE-006, HLR-FUE-017, HLR-CHN-010 and HLR-MOD-001: a threshold that is
 * exceeded again and again must not switch a command again and again (PR-034). It also supports HLR-MOD-003: every start of a
 * healthy engine succeeds, whatever the pilot did before (PR-036), and with one fault only the known limits prevent a start (PR-038).
 *
 * Usage: fault_campaign engine | flight | range | slow | lever | start | pilot | both
 * Exit code 0: all limits were kept.
 */
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "engine_model.h"

#define FLIGHT_RUNS 4000U
#define RANGE_RUNS 150U
#define START_RUNS 3000U
#define SLOW_CYCLES 360000U /* 1 h */
#define PILOT_RUNS 1000U
#define PILOT_STARTS 10U /* In every run */

static simulation_t sim;
static uint32_t     randomState;
static uint32_t     failureCount;
static uint32_t     faultRuns[9][2]; /* Runs with every kind of fault in every channel */
static uint32_t     commandChanges;  /* Largest number of changes of one on/off command in one run */

/* Pseudo random number 0 .. count - 1 (splitmix32). A simple linear generator is not enough here: seeded for every run, some
 * combinations of channel and kind of fault never came */
static uint32_t draw(uint32_t count)
{
    uint32_t value;

    randomState += 0x9E3779B9U;
    value = randomState;
    value = (value ^ (value >> 16U)) * 0x21F0AAADU;
    value = (value ^ (value >> 15U)) * 0x735A2D97U;
    return (value ^ (value >> 15U)) % count;
}

/* Every run has its own numbers, so a single run can be repeated */
static void seed(uint32_t run, uint32_t variant)
{
    randomState = (variant << 16U) + run;
    randomState = draw(0xFFFFFFFFU);
}

static bool isRunning(void)
{
    const uint32_t active = simulationActiveChannel(&sim);

    return (active < 2U) && (sim.outputs[active].ownData.mode == MODE_RUN) && sim.engine.isBurning;
}

/* N1 demand, table F-2 of the SRD */
static float32_t demandOf(float32_t tla)
{
    static const float32_t points[][2] = {{0.0F, 28.0F}, {20.0F, 50.0F}, {40.0F, 72.0F}, {60.0F, 88.0F}, {78.0F, 100.0F}};
    uint32_t               i           = 1U;

    while ((i < 4U) && (tla > points[i][0]))
    {
        i++;
    }
    return points[i - 1U][1]
           + ((points[i][1] - points[i - 1U][1]) * (tla - points[i - 1U][0]) / (points[i][0] - points[i - 1U][0]));
}

static void fail(uint32_t run, const char *text)
{
    failureCount++;
    printf("  run %u failed: %s\n", (unsigned)run, text);
}

/* No on/off command changes more often than allowed */
static void checkCommands(uint32_t run, uint32_t changesMax)
{
    commandChanges = (sim.statistics.commandChanges > commandChanges) ? sim.statistics.commandChanges : commandChanges;
    if (sim.statistics.commandChanges > changesMax)
    {
        fail(run, "a command goes on and off");
    }
}

static void setSensorFault(uint32_t signal, uint32_t channel, float32_t value)
{
    sim.faults.isSensorBad[signal][channel] = true;
    sim.faults.badValue[signal][channel]    = value;
}

/* Faults 0 .. 4: sensor of this signal, 5 .. 8: channel, platform, CCDL reception, valve driver */
static void setChannelFault(uint32_t kind, uint32_t channel)
{
    sim.faults.isChannelDead[channel]       = (kind == 5U);
    sim.faults.isPlatformFaulty[channel]    = (kind == 6U);
    sim.faults.isLinkBroken[channel]        = (kind == 7U);
    sim.faults.isValveDriverFaulty[channel] = (kind == 8U);
}

/* The smallest number of runs that one kind of fault in one channel got */
static uint32_t leastRuns(void)
{
    uint32_t least = UINT32_MAX;

    for (uint32_t k = 0U; k < 9U; k++)
    {
        for (uint32_t c = 0U; c < 2U; c++)
        {
            least = (faultRuns[k][c] < least) ? faultRuns[k][c] : least;
        }
    }
    return least;
}

/* Random value between 0 and the largest value of the signal */
static float32_t drawValue(uint32_t signal)
{
    static const float32_t span[SIGNAL_COUNT] = {130.0F, 130.0F, 1200.0F, 2500.0F, 82.0F};

    return span[signal] * (float32_t)draw(101U) / 100.0F;
}

/* Lever movement in 0.5 s. Returns the largest N1 above and below the demands on the way until 20 s later */
static void moveLever(float32_t tla, float32_t *above, float32_t *below)
{
    const float32_t first = fmaxf(demandOf(sim.tla), demandOf(tla));
    const float32_t last  = fminf(demandOf(sim.tla), demandOf(tla));

    simulationClearStatistics(&sim);
    simulationMoveLever(&sim, tla, 50U);
    simulationRun(&sim, 2000U);
    *above = fmaxf(*above, sim.statistics.n1Max - first);
    *below = fmaxf(*below, last - sim.statistics.n1Min);
}

/* Engines that accelerate slower or faster than the nominal one, with a slower fuel valve. The limit of the fuel flow (surge
 * protection) decides about the time of the acceleration, so the 5 s of HLR-FUE-006 hold for the nominal response */
static void runEngines(void)
{
    static const float32_t responses[] = {0.7F, 1.0F, 1.4F};
    static const float32_t lags[]      = {0.04F, 0.08F};
    static const float32_t levers[]    = {40.0F, 50.0F, 40.0F, 78.0F, 0.0F, 20.0F, 0.0F}; /* Large and small steps */

    for (uint32_t i = 0U; i < 6U; i++)
    {
        const float32_t response = responses[i % 3U];
        const float32_t lag      = lags[i / 3U];
        uint32_t        cycles   = 50U;
        float32_t       above    = 0.0F;
        float32_t       below    = 0.0F;
        float32_t       ripple   = 0.0F;

        (void)simulationStartEngine(&sim, 0.0F);
        sim.faults.response = response;
        sim.faults.valveLag = lag;
        simulationRun(&sim, 1000U);
        simulationMoveLever(&sim, 78.0F, 50U);
        while ((sim.engine.n1 < 98.0F) && (cycles < 2000U))
        {
            simulationRun(&sim, 1U);
            cycles++;
        }
        moveLever(0.0F, &above, &below);
        for (uint32_t k = 0U; k < (sizeof(levers) / sizeof(levers[0])); k++)
        {
            moveLever(levers[k], &above, &below);
            simulationClearStatistics(&sim);
            simulationRun(&sim, 500U);
            ripple = fmaxf(ripple, sim.statistics.n1Max - sim.statistics.n1Min);
        }
        printf("Response %.1f, valve lag %.0f ms: N1 28 -> 98 %% in %.2f s, overshoot %.2f %%, undershoot %.2f %%, steady ripple %.2f %%\n",
               (double)response, (double)(lag * 1000.0F), (double)cycles / 100.0, (double)above, (double)below, (double)ripple);
        if ((above > 1.0F) || (below > 1.0F) || (ripple > 0.5F) || !isRunning())
        {
            fail(i, "control quality");
        }
        if ((response >= 1.0F) && (cycles > 500U))
        {
            fail(i, "acceleration time");
        }
    }
}

/* One fault that can be detected, during flight: any lever position, any lever movement before and after the fault */
static void runFlight(void)
{
    float32_t deviation = 0.0F;
    uint32_t  bothRun   = 0U;
    uint32_t  noneRun   = 0U;

    for (uint32_t run = 1U; run <= FLIGHT_RUNS; run++)
    {
        uint32_t  channel;
        uint32_t  kind;
        uint32_t  cycles;
        float32_t tla;

        seed(run, 0U);
        channel = draw(2U);
        kind    = draw(9U);
        tla     = (float32_t)draw(79U);
        faultRuns[kind][channel]++;
        (void)simulationStartEngine(&sim, tla);
        tla    = (float32_t)draw(79U);
        cycles = 20U + draw(200U);
        simulationMoveLever(&sim, tla, cycles);
        simulationRun(&sim, draw(400U));
        setChannelFault(kind, channel);
        if (kind < SIGNAL_COUNT)
        {
            /* No signal or a jump to another value */
            const float32_t value = drawValue(kind);

            setSensorFault(kind, channel, (draw(4U) == 0U) ? NAN : value);
        }
        tla    = (float32_t)draw(79U);
        cycles = 20U + draw(200U);
        simulationMoveLever(&sim, tla, cycles);
        simulationRun(&sim, 2000U);
        bothRun = (sim.statistics.bothRun > bothRun) ? sim.statistics.bothRun : bothRun;
        noneRun = (sim.statistics.noneRun > noneRun) ? sim.statistics.noneRun : noneRun;
        checkCommands(run, 1U); /* The shut-off valve, when the other channel takes over */
        if (!isRunning())
        {
            fail(run, "engine stopped");
        }
        else if ((sim.statistics.bothRun > 3U) || (sim.statistics.noneRun > 2U) || (sim.statistics.changes > 1U))
        {
            fail(run, "change of the channel");
        }
        else if ((sim.statistics.n1Max > 101.0F) || (sim.statistics.n2Max > 102.0F))
        {
            fail(run, "speed limit");
        }
        else
        {
            deviation = fmaxf(deviation, (kind < SIGNAL_COUNT) ? 0.0F : fabsf(sim.engine.n1 - demandOf(tla)));
        }
    }
    printf("%u runs with one random fault each, every fault in every channel at least %u times: %u failures\n", (unsigned)FLIGHT_RUNS,
           (unsigned)leastRuns(), (unsigned)failureCount);
    printf("Longest time with both channels in control %u ms, without a channel in control %u ms\n", (unsigned)(bothRun * 10U),
           (unsigned)(noneRun * 10U));
    printf("Largest final error of N1 after a fault of a channel, the CCDL or a valve driver: %.2f %%\n", (double)deviation);
    printf("An on/off command of a channel changes at most %u time(s) in a run\n", (unsigned)commandChanges);
}

/* One sensor stays inside of its range, but is wrong. The other one is healthy, so nobody knows which one is right */
static void runRange(void)
{
    static const char *const names[] = {"N1", "N2", "ITT", "PS3", "TLA"};
    static const char *const kinds[] = {"stays at its value", "drifts up", "drifts down", "jumps"};
    static const float32_t   drift[] = {0.02F, 0.02F, 0.2F, 2.0F, 0.02F};
    static const float32_t   min[]   = {0.0F, 0.0F, -60.0F, 10.0F, -2.0F};
    static const float32_t   max[]   = {130.0F, 130.0F, 1200.0F, 2500.0F, 82.0F};

    printf("%u runs each. The engine keeps running, no on/off command changes and N1 stays at most 2 %% above the demand\n",
           (unsigned)RANGE_RUNS);
    for (uint32_t variant = 0U; variant < (4U * SIGNAL_COUNT); variant++)
    {
        const uint32_t  signal = variant / 4U;
        const uint32_t  kind   = variant % 4U;
        const float32_t rate   = (kind == 1U) ? drift[signal] : ((kind == 2U) ? -drift[signal] : 0.0F);
        float32_t       above  = 0.0F;
        float32_t       n1Min  = 100.0F;

        for (uint32_t run = 1U; run <= RANGE_RUNS; run++)
        {
            uint32_t  channel;
            uint32_t  cycles;
            float32_t tla;
            float32_t start;
            float32_t value;

            seed(run, variant);
            channel = draw(2U);
            tla     = (float32_t)draw(79U);
            (void)simulationStartEngine(&sim, tla);
            sim.faults.ittOffset = ((run % 3U) == 0U) ? 40.0F : 0.0F; /* Worn engine */
            tla                  = (float32_t)draw(79U);
            cycles               = 20U + draw(200U);
            simulationMoveLever(&sim, tla, cycles);
            simulationRun(&sim, draw(600U));
            tla    = (float32_t)draw(79U);
            cycles = 20U + draw(200U);
            start  = sim.tla;
            value  = (kind == 3U) ? drawValue(signal) : sim.inputs[channel].sensors[signal][SENSOR_OWN].value;
            for (uint32_t n = 1U; n <= 6000U; n++)
            {
                value = fminf(fmaxf(value + rate, min[signal]), max[signal]);
                setSensorFault(signal, channel, value);
                sim.tla = (n < cycles) ? (start + ((tla - start) * (float32_t)n / (float32_t)cycles)) : tla;
                simulationRun(&sim, 1U);
                if (n == 2000U)
                {
                    simulationClearStatistics(&sim);
                }
            }
            above = fmaxf(above, sim.statistics.n1Max - demandOf(tla));
            n1Min = fminf(n1Min, sim.statistics.n1Min);
            checkCommands(run, 0U);
            if (!isRunning())
            {
                fail(run, "engine stopped");
            }
            else if ((sim.statistics.n1Max - demandOf(tla)) > 2.0F)
            {
                fail(run, "N1 too high");
            }
            else
            {
                /* This run kept the limits */
            }
        }
        printf("  %-3s %-19s N1 at most %.2f %% above the demand, smallest N1 %.1f %%\n", names[signal], kinds[kind], (double)above,
               (double)n1Min);
    }
}

/* One sensor drifts for an hour through the tolerance of its comparison. While the difference is close to the tolerance, the noise
 * makes every sample good or bad by chance. Channel, commands and thrust must not follow */
static void runSlow(void)
{
    static const char *const names[]   = {"N1", "N2", "ITT", "PS3", "TLA"};
    static const float32_t   offsets[] = {6.0F, 6.0F, 80.0F, 100.0F, 6.0F}; /* Twice the tolerances of table S-1 */

    printf("Lever at 60 degrees, one sensor drifts within 1 h to twice the tolerance\n");
    for (uint32_t run = 0U; run < (4U * SIGNAL_COUNT); run++)
    {
        const uint32_t  signal  = run / 4U;
        const uint32_t  channel = run % 2U;
        const float32_t offset  = ((run % 4U) < 2U) ? offsets[signal] : -offsets[signal];
        uint32_t        faults  = 0U; /* Last fault word of channel A */
        uint32_t        reports = 0U; /* Changes of the fault word */
        float32_t       lowest;
        float32_t       rise = 0.0F; /* Largest N1 above an earlier value */

        (void)simulationStartEngine(&sim, 60.0F);
        lowest = sim.engine.n1;
        for (uint32_t n = 1U; n <= SLOW_CYCLES; n++)
        {
            sim.faults.sensorOffset[signal][channel] = offset * (float32_t)n / (float32_t)SLOW_CYCLES;
            simulationRun(&sim, 1U);
            lowest = fminf(lowest, sim.engine.n1);
            rise   = fmaxf(rise, sim.engine.n1 - lowest);
            if (sim.outputs[CHANNEL_A].faults != faults)
            {
                faults = sim.outputs[CHANNEL_A].faults;
                reports++;
            }
        }
        printf("  %-3s of channel %c %+7.1f: smallest N1 %.1f %%, largest rise %.2f %%, fault word changes %u time(s)\n", names[signal],
               (channel == CHANNEL_A) ? 'A' : 'B', (double)offset, (double)sim.statistics.n1Min, (double)rise, (unsigned)reports);
        checkCommands(run, 0U);
        if (!isRunning() || (sim.statistics.changes > 0U) || (rise > 0.5F))
        {
            fail(run, "channel or thrust goes back and forth");
        }
    }
}

/* The pilot pushes the lever at take-off so hard that both TLA sensors leave their good range (excluded by ASM-16). SYS-22: the
 * thrust comes back without a restart of the engine */
static void runLever(void)
{
    static const uint32_t cycles[] = {4U, 5U, 10U, 100U, 500U}; /* A sensor is faulty from the 5th bad sample on */

    printf("Take-off, both TLA sensors at 83 degrees (good range up to 82), then back at 78 degrees\n");
    for (uint32_t run = 0U; run < (sizeof(cycles) / sizeof(cycles[0])); run++)
    {
        float32_t n1Min;
        uint32_t  last = 0U; /* Last cycle below 98 % after the lever is back */

        (void)simulationStartEngine(&sim, 78.0F);
        simulationClearStatistics(&sim);
        sim.tla = 83.0F;
        simulationRun(&sim, cycles[run]);
        sim.tla = 78.0F;
        for (uint32_t i = 1U; i <= 2000U; i++)
        {
            simulationRun(&sim, 1U);
            last = (sim.engine.n1 < 98.0F) ? i : last;
        }
        n1Min = sim.statistics.n1Min;
        checkCommands(run, 0U);
        printf("  %4u ms: smallest N1 %5.1f %%, back at 98 %% %.1f s after the lever\n", (unsigned)(cycles[run] * 10U), (double)n1Min,
               (double)last / 100.0);
        if (!isRunning() || (sim.outputs[0].faults != 0U) || (last > 1000U))
        {
            fail(run, "thrust does not come back");
        }
    }
}

/* One fault at a random time of the start. Either the engine reaches idle or the software gives up safely */
static void runStart(void)
{
    uint32_t  abortCount = 0U;
    float32_t ittMax     = 0.0F;

    for (uint32_t run = 1U; run <= START_RUNS; run++)
    {
        uint32_t channel;
        uint32_t kind;
        uint32_t how;

        seed(run, 1000U);
        channel = draw(2U);
        kind    = draw(9U);
        faultRuns[kind][channel]++;
        simulationInit(&sim);
        simulationRun(&sim, 200U);
        sim.isMasterOn = true;
        simulationRun(&sim, draw(2600U));
        setChannelFault(kind, channel);
        how = draw(4U);
        if (kind < SIGNAL_COUNT)
        {
            const float32_t values[] = {NAN, sim.inputs[channel].sensors[kind][SENSOR_OWN].value, 0.0F, drawValue(kind)};

            setSensorFault(kind, channel, values[how]);
        }
        simulationRun(&sim, 9100U);
        ittMax = fmaxf(ittMax, sim.statistics.ittMax);
        checkCommands(run, 3U); /* The coil: on and off in its test, on after an overspeed */
        if (isRunning())
        {
            if (fabsf(sim.engine.n1 - 28.0F) > 5.0F)
            {
                fail(run, "not at idle");
            }
        }
        else
        {
            const channelData_t *data = &sim.outputs[CHANNEL_A].ownData;

            abortCount++;
            if (sim.engine.isBurning || ((data->mode != MODE_ABORT) && (sim.outputs[CHANNEL_B].ownData.mode != MODE_ABORT)))
            {
                fail(run, "neither running nor aborted");
            }
            if ((kind >= SPOOL_COUNT) || !(sim.faults.badValue[kind][channel] > 106.0F))
            {
                /* Known limit 6 of the SDD: below 20 % speed a single wrong high speed sample is enough for the overspeed trip */
                fail(run, "given up without a wrong overspeed");
            }
            printf("  run %u: %s %u of channel %c at %.0f %%, abort reason %u\n", (unsigned)run, (kind < SIGNAL_COUNT) ? "sensor" : "fault",
                   (unsigned)kind, (channel == CHANNEL_A) ? 'A' : 'B', (double)sim.faults.badValue[(kind < SIGNAL_COUNT) ? kind : 0U][channel],
                   (unsigned)data->abortReason);
        }
    }
    if (ittMax > 600.0F)
    {
        fail(0U, "ITT above the start limit");
    }
    printf("%u starts with one random fault, every fault in every channel at least %u times: %u given up safely, the others reached "
           "idle. Largest ITT %.0f degC, %u failures\n",
           (unsigned)START_RUNS, (unsigned)leastRuns(), (unsigned)abortCount, (double)ittMax, (unsigned)failureCount);
    printf("An on/off command of a channel changes at most %u times in a start\n", (unsigned)commandChanges);
}

/* The pilot moves the lever to a random angle and waits up to 5 s */
static void moveAtRandom(void)
{
    const float32_t tla = (float32_t)draw(79U);

    simulationMoveLever(&sim, tla, 30U + draw(270U)); /* ASM-16: at least 0.3 s */
    simulationRun(&sim, draw(500U));
}

/* SYS-08: no fuel 50 ms after the master switch is OFF. SYS-03: limits of the engine since the last simulationClearStatistics() */
static void switchOff(uint32_t run)
{
    sim.isMasterOn = false;
    simulationRun(&sim, 5U);
    if (sim.engine.fuelFlow > 0.0F)
    {
        fail(run, "fuel with the master switch OFF");
    }
    if ((sim.statistics.n1Max > 101.0F) || (sim.statistics.n2Max > 102.0F) || (sim.statistics.ittMax > 885.0F))
    {
        fail(run, "limit of the engine");
    }
}

/* No fault, but sensor noise and a pilot who moves the lever and the master switch at random times. No start may be given up, nothing
 * may be reported as a fault */
static void runPilot(void)
{
    const uint32_t untested = 1UL << FAULT_BIT_OVERSPEED_TEST; /* Reported until the first test has passed, not a fault */
    uint32_t       cycles   = 0U;
    uint32_t       runCount = 0U; /* Starts that reached MODE_RUN */
    float32_t      n1Max    = 0.0F;
    float32_t      n2Max    = 0.0F;
    float32_t      ittMax   = 0.0F;

    for (uint32_t run = 1U; run <= PILOT_RUNS; run++)
    {
        seed(run, 2000U);
        simulationInit(&sim);
        sim.faults.noise = 1.0F;
        simulationRun(&sim, 200U);
        for (uint32_t start = 0U; start < PILOT_STARTS; start++)
        {
            /* Master switch ON for 20 ms to 60 s, then OFF for 20 ms to 15 s */
            const uint32_t end    = sim.cycle + 2U + draw(6000U);
            uint32_t       faults = 0U;
            bool           hasRun = false;

            simulationClearStatistics(&sim);
            sim.isMasterOn = true;
            simulationRun(&sim, 2U);
            while (sim.cycle < end)
            {
                moveAtRandom();
                faults |= sim.outputs[CHANNEL_A].faults | sim.outputs[CHANNEL_B].faults;
                hasRun = hasRun || isRunning();
                if (sim.outputs[CHANNEL_A].ownData.mode == MODE_ABORT)
                {
                    fail(run, "start given up");
                    break;
                }
            }
            switchOff(run);
            checkCommands(run, 2U);
            if (((faults & ~untested) != 0U) || (sim.statistics.changes > 0U))
            {
                fail(run, "fault reported or channel changed");
            }
            n1Max  = fmaxf(n1Max, sim.statistics.n1Max);
            n2Max  = fmaxf(n2Max, sim.statistics.n2Max);
            ittMax = fmaxf(ittMax, sim.statistics.ittMax);
            runCount += hasRun ? 1U : 0U;
            simulationRun(&sim, draw(1500U));
        }
        cycles += sim.cycle;
        /* The last start gets enough time */
        sim.isMasterOn = true;
        simulationRun(&sim, 9600U);
        if (!isRunning())
        {
            fail(run, "last start");
        }
    }
    printf("%u starts in %.0f h, %u of them had enough time to finish: %u failures\n", (unsigned)(PILOT_RUNS * PILOT_STARTS),
           (double)cycles / 360000.0, (unsigned)runCount, (unsigned)failureCount);
    printf("Largest N1 %.1f %%, N2 %.1f %%, ITT %.0f degC. An on/off command changes at most %u times in a start\n", (double)n1Max,
           (double)n2Max, (double)ittMax, (unsigned)commandChanges);
}

/* Fault kinds of setChannelFault(). A channel that gets its power back starts its software again */
static void switchFault(uint32_t kind, uint32_t channel, float32_t value, bool isOn)
{
    const bool wasDead = sim.faults.isChannelDead[channel];

    if (kind < SIGNAL_COUNT)
    {
        sim.faults.isSensorBad[kind][channel] = isOn;
        sim.faults.badValue[kind][channel]    = value;
    }
    else
    {
        setChannelFault(isOn ? kind : 0U, channel);
        if (wasDead && !isOn)
        {
            simulationResetChannel(&sim, channel);
        }
    }
}

/* One permanent or intermittent fault from a random time on, sensor noise and the random pilot. The fault never stops a running engine.
 * A start may fail only with a wrong high speed (known limit 6 of the SDD) or a wrong high N2 or ITT (limit 7) */
static void runFaultyPilot(void)
{
    uint32_t heldCount  = 0U; /* Last starts that did not begin */
    uint32_t abortCount = 0U; /* Last starts that were given up */

    for (uint32_t run = 1U; run <= PILOT_RUNS; run++)
    {
        uint32_t  channel;
        uint32_t  kind;
        uint32_t  how;
        uint32_t  begin; /* Cycle of the fault */
        bool      isIntermittent;
        bool      hasFault = false;
        float32_t value    = NAN;

        seed(run, 3000U);
        channel        = draw(2U);
        kind           = draw(9U);
        how            = draw(4U);
        begin          = draw(12000U);
        isIntermittent = (draw(3U) == 0U);
        faultRuns[kind][channel]++;
        simulationInit(&sim);
        sim.faults.noise = 1.0F;
        simulationRun(&sim, 200U);
        for (uint32_t start = 1U; start <= PILOT_STARTS; start++)
        {
            const bool     isLast = (start == PILOT_STARTS);
            const uint32_t end    = sim.cycle + (isLast ? 16000U : (2U + draw(6000U))); /* The last start gets enough time */
            bool           hasRun = false;

            simulationClearStatistics(&sim);
            sim.isMasterOn = true;
            simulationRun(&sim, 2U);
            while (sim.cycle < end)
            {
                if (sim.cycle >= begin)
                {
                    if (!hasFault && (kind < SIGNAL_COUNT))
                    {
                        const float32_t values[] = {NAN, sim.inputs[channel].sensors[kind][SENSOR_OWN].value, 0.0F, drawValue(kind)};

                        value = values[how];
                    }
                    hasFault = true;
                    switchFault(kind, channel, value, !isIntermittent || (draw(2U) == 0U));
                }
                moveAtRandom();
                if (hasRun && !isRunning())
                {
                    fail(run, "engine stopped");
                    break;
                }
                hasRun = isRunning();
            }
            if (isLast && !hasRun)
            {
                const bool isAborted = (sim.outputs[CHANNEL_A].ownData.mode == MODE_ABORT) || (sim.outputs[CHANNEL_B].ownData.mode == MODE_ABORT);

                heldCount += isAborted ? 0U : 1U;
                abortCount += isAborted ? 1U : 0U;
                if (sim.engine.fuelFlow > 0.0F)
                {
                    fail(run, "fuel, but the engine does not run");
                }
                if (!((kind < SPOOL_COUNT) && (value > 106.0F)) && !((kind == SIGNAL_N2) && (value > 50.0F))
                    && !((kind == SIGNAL_ITT) && (value > 250.0F)))
                {
                    fail(run, "last start");
                }
            }
            switchOff(run);
            if (!isIntermittent)
            {
                checkCommands(run, 3U); /* The coil: on and off in its test, on after an overspeed */
            }
            simulationRun(&sim, draw(1500U));
        }
    }
    printf("%u runs of %u starts with one permanent or intermittent fault, every fault in every channel at least %u times: %u failures\n",
           (unsigned)PILOT_RUNS, (unsigned)PILOT_STARTS, (unsigned)leastRuns(), (unsigned)failureCount);
    printf("Last start of the run, with enough time: %u reach MODE_RUN, %u do not begin, %u are given up. The last two only with a sensor "
           "that is wrong and high\n",
           (unsigned)(PILOT_RUNS - heldCount - abortCount), (unsigned)heldCount, (unsigned)abortCount);
    printf("With a permanent fault an on/off command changes at most %u times in a start\n", (unsigned)commandChanges);
}

int main(int argc, char **argv)
{
    const char *part = (argc == 2) ? argv[1] : "";

    if (strcmp(part, "engine") == 0)
    {
        runEngines();
    }
    else if (strcmp(part, "flight") == 0)
    {
        runFlight();
    }
    else if (strcmp(part, "range") == 0)
    {
        runRange();
    }
    else if (strcmp(part, "slow") == 0)
    {
        runSlow();
    }
    else if (strcmp(part, "lever") == 0)
    {
        runLever();
    }
    else if (strcmp(part, "start") == 0)
    {
        runStart();
    }
    else if (strcmp(part, "pilot") == 0)
    {
        runPilot();
    }
    else if (strcmp(part, "both") == 0)
    {
        runFaultyPilot();
    }
    else
    {
        printf("Usage: fault_campaign engine | flight | range | slow | lever | start | pilot | both\n");
        failureCount = 1U;
    }
    return (failureCount == 0U) ? 0 : 1;
}
