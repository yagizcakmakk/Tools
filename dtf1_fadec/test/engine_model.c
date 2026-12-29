/**
 * @file  engine_model.c
 * @brief Simplified model of the DTF-1 engine with its sensors and two EEC channels, for the closed loop tests.
 *
 * Two spools, quasi-stationary gas path. The numbers are chosen, not measured: they give the speeds, temperatures and
 * times that are usual for a turbofan of about 10 kN. The model does not calculate surge.
 */
#include "engine_model.h"

#include <string.h>

#define DT 0.01F

typedef struct
{
    float32_t x;
    float32_t y;
} point_t;

/* Stationary values over N2 */
static const point_t fuelOverN2[] = {{0.0F, 0.0F}, {20.0F, 25.0F}, {40.0F, 48.0F}, {60.0F, 90.0F}, {80.0F, 205.0F}, {90.0F, 325.0F}, {100.0F, 480.0F}, {120.0F, 900.0F}};
static const point_t n1OverN2[]   = {{0.0F, 0.0F}, {20.0F, 4.0F}, {40.0F, 14.0F}, {60.0F, 28.0F}, {80.0F, 62.0F}, {90.0F, 82.0F}, {100.0F, 101.0F}, {120.0F, 125.0F}};
static const point_t ps3OverN2[]  = {{0.0F, 101.0F}, {20.0F, 130.0F}, {40.0F, 220.0F}, {60.0F, 400.0F}, {80.0F, 900.0F}, {90.0F, 1400.0F}, {100.0F, 2000.0F}, {120.0F, 2400.0F}};
static const point_t ittOverN2[]  = {{0.0F, 15.0F}, {20.0F, 330.0F}, {40.0F, 430.0F}, {60.0F, 470.0F}, {80.0F, 610.0F}, {90.0F, 710.0F}, {100.0F, 835.0F}, {120.0F, 1050.0F}};
/* Acceleration (%/s) per kg/h of excess fuel, over N2 */
static const point_t gainOverN2[] = {{0.0F, 0.10F}, {40.0F, 0.14F}, {60.0F, 0.17F}, {80.0F, 0.11F}, {100.0F, 0.085F}, {120.0F, 0.08F}};

#define LOOKUP(table, x) lookup((table), sizeof(table) / sizeof((table)[0]), (x))

static float32_t lookup(const point_t *table, size_t count, float32_t x)
{
    size_t i = 1U;

    while ((i < (count - 1U)) && (x > table[i].x))
    {
        i++;
    }
    return table[i - 1U].y + ((table[i].y - table[i - 1U].y) * (x - table[i - 1U].x) / (table[i].x - table[i - 1U].x));
}

static void updateEngine(engine_t *engine, const faults_t *faults, float32_t valveCommand, bool isValveOpen, bool isCoilOn,
                         bool isIgnitionOn, bool isStarterOn)
{
    float32_t acceleration;
    float32_t ittTarget = 15.0F;

    /* Metering valve: 40 ms lag, shut-off valve in series */
    engine->valve += ((faults->isValveStuckOpen ? 600.0F : valveCommand) - engine->valve) * (DT / 0.04F);
    engine->fuelFlow = (isValveOpen && !isCoilOn) ? engine->valve : 0.0F;

    if (engine->fuelFlow < 20.0F)
    {
        engine->isBurning = false;
    }
    else if (isIgnitionOn && (engine->n2 > 15.0F) && !faults->isLightOffImpossible)
    {
        engine->isBurning = true;
    }

    if (engine->isBurning)
    {
        const float32_t needed = LOOKUP(fuelOverN2, engine->n2);

        acceleration = (engine->fuelFlow - needed) * LOOKUP(gainOverN2, engine->n2);
        ittTarget    = LOOKUP(ittOverN2, engine->n2) + (260.0F * (engine->fuelFlow - needed) / (needed + 60.0F)) + faults->ittOffset;
    }
    else
    {
        acceleration = -0.16F * engine->n2;
    }
    if (isStarterOn && (engine->n2 < 50.0F))
    {
        acceleration += 0.25F * (50.0F - engine->n2) * 0.55F;
    }
    engine->n2 += acceleration * DT;
    engine->n1 += ((faults->n1Factor * LOOKUP(n1OverN2, engine->n2)) - engine->n1) * (DT / 0.45F);
    engine->itt += (ittTarget - engine->itt) * (DT / (engine->isBurning ? 0.5F : 4.0F));
    engine->n2Peak  = (engine->n2 > engine->n2Peak) ? engine->n2 : engine->n2Peak;
    engine->ittPeak = (engine->itt > engine->ittPeak) ? engine->itt : engine->ittPeak;
}

static void readSensors(simulation_t *sim)
{
    const float32_t values[SIGNAL_COUNT] = {sim->engine.n1, sim->engine.n2, sim->engine.itt,
                                            LOOKUP(ps3OverN2, sim->engine.n2), sim->tla};

    for (uint32_t c = 0U; c < 2U; c++)
    {
        const uint32_t other  = 1U - c;
        eecInputs_t   *inputs = &sim->inputs[c];

        for (uint32_t s = 0U; s < SIGNAL_COUNT; s++)
        {
            inputs->sensors[s][SENSOR_OWN].value     = sim->faults.isSensorBad[s][c] ? sim->faults.badValue[s][c] : values[s];
            inputs->sensors[s][SENSOR_OWN].isValid   = true;
            inputs->sensors[s][SENSOR_CROSS].value   = sim->faults.isSensorBad[s][other] ? sim->faults.badValue[s][other] : values[s];
            inputs->sensors[s][SENSOR_CROSS].isValid = !sim->faults.isLinkBroken && !sim->faults.isChannelDead[other];
        }
        inputs->isMasterOn        = sim->isMasterOn;
        inputs->isPlatformOk      = !sim->faults.isPlatformFaulty[c];
        inputs->isFuelValveOk     = !(sim->faults.isValveDriverFaulty[c] && sim->outputs[c].ownData.isInControl);
        inputs->isOverspeedCoilOn = sim->outputs[c].isOverspeedCoilOn;
        inputs->isCrossInControl  = sim->outputs[other].ownData.isInControl;
        inputs->isCrossDataValid  = !sim->faults.isLinkBroken && !sim->faults.isChannelDead[other];
        inputs->crossData         = sim->outputs[other].ownData;
    }
}

void simulationInit(simulation_t *sim)
{
    memset(sim, 0, sizeof(*sim));
    sim->engine.itt        = 15.0F;
    sim->faults.n1Factor   = 1.0F;
    simulationResetChannel(sim, CHANNEL_A);
    simulationResetChannel(sim, CHANNEL_B);
}

void simulationResetChannel(simulation_t *sim, uint32_t channel)
{
    memset(&sim->outputs[channel], 0, sizeof(sim->outputs[channel]));
    eecAppInit(&sim->app[channel], channel == CHANNEL_A);
}

uint32_t simulationActiveChannel(const simulation_t *sim)
{
    const bool isActiveA = sim->outputs[CHANNEL_A].ownData.isInControl;
    const bool isActiveB = sim->outputs[CHANNEL_B].ownData.isInControl;

    return isActiveA ? (isActiveB ? 3U : CHANNEL_A) : (isActiveB ? CHANNEL_B : 2U);
}

/* Actuators: both channels can drive them. An undriven shut-off valve closes after 50 ms */
static void driveActuators(simulation_t *sim)
{
    engine_t *engine     = &sim->engine;
    float32_t command    = 0.0F;
    uint32_t  drivers    = 0U;
    bool      isOpen     = false;
    bool      isCoilOn   = false;
    bool      isIgnition = false;
    bool      isStarter  = false;

    for (uint32_t c = 0U; c < 2U; c++)
    {
        const eecOutputs_t *outputs = &sim->outputs[c];

        if (outputs->ownData.isInControl)
        {
            command += sim->faults.isValveDriverFaulty[c] ? engine->valve : outputs->fuelFlow;
            drivers++;
        }
        isOpen     = isOpen || outputs->isFuelValveOpen;
        isIgnition = isIgnition || outputs->isIgnitionOn;
        isStarter  = isStarter || outputs->isStarterOn;
        isCoilOn   = isCoilOn || outputs->isOverspeedCoilOn;
    }
    if (drivers > 0U)
    {
        command /= (float32_t)drivers;
        engine->isValveOpen    = isOpen;
        engine->undrivenCycles = 0U;
    }
    else
    {
        command = engine->valve;
        engine->undrivenCycles++;
        engine->isValveOpen = engine->isValveOpen && (engine->undrivenCycles < 5U);
    }
    updateEngine(engine, &sim->faults, command, engine->isValveOpen, isCoilOn, isIgnition, isStarter);
}

void simulationRun(simulation_t *sim, uint32_t cycles)
{
    for (uint32_t i = 0U; i < cycles; i++)
    {
        readSensors(sim);
        for (uint32_t c = 0U; c < 2U; c++)
        {
            if (sim->faults.isChannelDead[c])
            {
                memset(&sim->outputs[c], 0, sizeof(sim->outputs[c]));
            }
            else
            {
                eecAppStep(&sim->app[c], &sim->inputs[c], &sim->outputs[c]);
            }
        }
        driveActuators(sim);
        sim->cycle++;
    }
}

bool simulationStartEngine(simulation_t *sim, float32_t tla)
{
    simulationInit(sim);
    simulationRun(sim, 200U);
    sim->isMasterOn = true;
    simulationRun(sim, 5000U);
    sim->tla = tla;
    simulationRun(sim, 2000U);
    return (sim->outputs[CHANNEL_A].ownData.mode == MODE_RUN) && (simulationActiveChannel(sim) == CHANNEL_A);
}
