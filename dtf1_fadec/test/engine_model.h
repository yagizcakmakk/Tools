/**
 * @file  engine_model.h
 * @brief Simplified model of the DTF-1 engine with its sensors and two EEC channels, for the closed loop tests.
 */
#ifndef ENGINE_MODEL_H
#define ENGINE_MODEL_H

#include "eec_app.h"

#define CHANNEL_A 0U
#define CHANNEL_B 1U

/* State of the engine */
typedef struct
{
    float32_t n1;        /* % */
    float32_t n2;        /* % */
    float32_t itt;       /* degC */
    float32_t fuelFlow;  /* kg/h at the nozzles */
    float32_t valve;     /* kg/h, position of the fuel metering valve */
    bool      isValveOpen;  /* Shut-off valve */
    uint32_t  undrivenCycles; /* Cycles since a channel drove the shut-off valve */
    bool      isBurning;
    float32_t n2Peak;    /* Largest N2 so far */
    float32_t ittPeak;   /* Largest ITT so far */
} engine_t;

/* Faults that a test can switch on */
typedef struct
{
    bool      isPlatformFaulty[2];                         /* Channel hardware faulty */
    bool      isChannelDead[2];                            /* Channel without power: all outputs off, no data */
    bool      isValveDriverFaulty[2];                      /* Channel cannot move the fuel valve */
    bool      isLinkBroken;                                /* CCDL in both directions */
    bool      isSensorBad[SIGNAL_COUNT][2];                /* Sensor of the channel reports the value below */
    float32_t badValue[SIGNAL_COUNT][2];
    bool      isValveStuckOpen;                            /* Metering valve runs to its largest flow */
    bool      isLightOffImpossible;                        /* Ignition without effect */
    float32_t ittOffset;                                   /* Added to the ITT of the engine */
    float32_t n1Factor;                                    /* 1 = normal, a smaller value gives less N1 for the same N2 */
} faults_t;

typedef struct
{
    eecApp_t     app[2];
    eecInputs_t  inputs[2];
    eecOutputs_t outputs[2];
    engine_t     engine;
    faults_t     faults;
    float32_t    tla;
    bool         isMasterOn;
    uint32_t     cycle;       /* Cycles since power-up */
} simulation_t;

/* Power-up of both channels with the engine at rest */
void simulationInit(simulation_t *sim);
/* Restarts the software of one channel */
void simulationResetChannel(simulation_t *sim, uint32_t channel);
/* Runs both channels and the engine for a number of cycles of 10 ms */
void simulationRun(simulation_t *sim, uint32_t cycles);
/* Starts the engine and waits until it is stable at the given thrust lever angle. Returns false if it does not get there */
bool simulationStartEngine(simulation_t *sim, float32_t tla);
/* Channel in control, 2 if none, 3 if both */
uint32_t simulationActiveChannel(const simulation_t *sim);

#endif /* ENGINE_MODEL_H */
