/**
 * @file  engine_model.h
 * @brief Simplified model of the DTF-1 engine with its sensors and two EEC channels, for the closed loop tests.
 */
#ifndef ENGINE_MODEL_H
#define ENGINE_MODEL_H

#include "eec_app.h"

#define CHANNEL_A 0U
#define CHANNEL_B 1U
/* On/off commands of a channel: shut-off valve, ignition, starter, overspeed coil */
#define COMMAND_COUNT 4U

/* State of the engine */
typedef struct
{
    float32_t n1;        /* % */
    float32_t n2;        /* % */
    float32_t itt;       /* degC */
    float32_t ps3;       /* kPa */
    float32_t fuelFlow;  /* kg/h at the nozzles */
    float32_t valve;     /* kg/h, position of the fuel metering valve */
    bool      isValveOpen;  /* Shut-off valve */
    uint32_t  undrivenCycles; /* Cycles since a channel drove the shut-off valve */
    bool      isBurning;
} engine_t;

/* Faults that a test can switch on */
typedef struct
{
    bool      isPlatformFaulty[2];                         /* Channel hardware faulty */
    bool      isChannelDead[2];                            /* Channel without power: all outputs off, no data */
    bool      isValveDriverFaulty[2];                      /* Channel cannot move the fuel valve */
    bool      isLinkBroken[2];                             /* The channel receives nothing over the CCDL */
    bool      isSensorBad[SIGNAL_COUNT][2];                /* Sensor of the channel reports the value below */
    float32_t badValue[SIGNAL_COUNT][2];
    float32_t sensorOffset[SIGNAL_COUNT][2];               /* Added to the samples of a sensor that is not bad */
    bool      isValveStuckOpen;                            /* Metering valve runs to its largest flow */
    bool      isLightOffImpossible;                        /* Ignition without effect */
    float32_t ittOffset;                                   /* Added to the ITT of the engine */
    float32_t drag;                                        /* Additional deceleration of N2, %/s */
    float32_t ps3Factor;                                   /* 1 = normal, a smaller value stands for a surge */
    float32_t n1Factor;                                    /* 1 = normal, a smaller value gives less N1 for the same N2 */
    float32_t noise;                                       /* Sensor noise: 1 = largest value of ASM-15, 0 = none */
    float32_t response;                                    /* 1 = normal, multiplies the acceleration of the burning engine */
    float32_t valveLag;                                    /* Time constant of the metering valve, 0.04 s = normal */
} faults_t;

/* What happened since simulationClearStatistics() */
typedef struct
{
    float32_t n1Min;
    float32_t n1Max;
    float32_t n2Max;
    float32_t ittMax;
    float32_t fuelMax;     /* Largest fuel flow command, kg/h */
    float32_t ratioMax;    /* Largest quotient of fuel flow command and its limit in MODE_RUN (table F-3 with the real N2 and PS3) */
    uint32_t  bothRun;     /* Longest run of cycles with both channels in control */
    uint32_t  noneRun;     /* Longest run of cycles without a channel in control */
    uint32_t  changes;     /* Changes of the channel in control */
    uint32_t  commandChanges; /* Largest number of changes of one on/off command of one channel */
} statistics_t;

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
    statistics_t statistics;
    uint32_t     both;        /* Current run of cycles with both channels in control */
    uint32_t     none;        /* Current run of cycles without a channel in control */
    uint32_t     lastActive;  /* Last channel that was in control alone */
    bool         lastCommands[2][COMMAND_COUNT];   /* On/off commands of the last cycle */
    uint32_t     commandChanges[2][COMMAND_COUNT]; /* Changes of every on/off command */
    uint32_t     random;      /* State of the noise generator */
    float32_t    samples[SIGNAL_COUNT][2]; /* Samples of the last cycle, the other channel gets them over the CCDL (ASM-04) */
} simulation_t;

/* Power-up of both channels with the engine at rest */
void simulationInit(simulation_t *sim);
/* Restarts the software of one channel */
void simulationResetChannel(simulation_t *sim, uint32_t channel);
/* Runs both channels and the engine for a number of cycles of 10 ms */
void simulationRun(simulation_t *sim, uint32_t cycles);
/* Moves the thrust lever evenly to a new angle, takes the given number of cycles */
void simulationMoveLever(simulation_t *sim, float32_t tla, uint32_t cycles);
/* Power-up, start and 20 s at the given thrust lever angle. Returns false if the engine does not run then */
bool simulationStartEngine(simulation_t *sim, float32_t tla);
/* Starts new statistics */
void simulationClearStatistics(simulation_t *sim);
/* Channel in control, 2 if none, 3 if both */
uint32_t simulationActiveChannel(const simulation_t *sim);

#endif /* ENGINE_MODEL_H */
