/**
 * @file  engine_mode.c
 * @brief Engine mode: start sequence, run, protective shutdown and the commands of starter, ignition and shut-off valve.
 */
#include "engine_mode.h"

/** Longest overspeed protection test: 0.5 s */
#define TEST_CYCLES_MAX (50U)
/** Longest cranking until the light-off speed: 20 s */
#define CRANK_CYCLES_MAX (2000U)
/** Longest wait for light-off: 10 s */
#define LIGHT_CYCLES_MAX (1000U)
/** Longest acceleration to idle: 60 s */
#define ACCEL_CYCLES_MAX (6000U)
/** N2 up to which a start begins, %. The starter must not engage at a higher speed */
#define N2_BEGIN_MAX (50.0F)
/** ITT up to which a start begins, degC. The light-off cannot be seen in a hotter engine */
#define ITT_BEGIN_MAX (250.0F)
/** N2 that is needed for light-off, % */
#define N2_LIGHT (20.0F)
/** N2 at which the start is complete, starter and ignition are switched off, % */
#define N2_RUN (58.0F)
/** N2 below which the engine does not sustain itself, % */
#define N2_FLAMEOUT (50.0F)
/** ITT rise that shows light-off, degC */
#define ITT_LIGHT_RISE (50.0F)
/** Largest ITT during a start, degC */
#define ITT_START_LIMIT (600.0F)

/** End conditions of a start phase */
typedef struct
{
    engineMode_t  nextMode;      /**< Mode after the phase @range MODE_CRANK .. MODE_RUN */
    uint32_t      cyclesMax;     /**< Longest duration in cycles @range 1 .. 6000 */
    abortReason_t timeoutReason; /**< Abort reason if the phase takes longer @range ABORT_TEST .. ABORT_HUNG */
} startPhase_t;

static const startPhase_t testPhase  = {MODE_CRANK, TEST_CYCLES_MAX, ABORT_TEST};   /**< MODE_TEST */
static const startPhase_t crankPhase = {MODE_LIGHT, CRANK_CYCLES_MAX, ABORT_CRANK}; /**< MODE_CRANK */
static const startPhase_t lightPhase = {MODE_ACCEL, LIGHT_CYCLES_MAX, ABORT_LIGHT}; /**< MODE_LIGHT */
static const startPhase_t accelPhase = {MODE_RUN, ACCEL_CYCLES_MAX, ABORT_HUNG};    /**< MODE_ACCEL */

/**
 * @brief Changes the mode and restarts the cycle count.
 * @param[in,out] state memory of the engine mode @range Not NULL
 * @param[in] mode new mode @range MODE_OFF .. MODE_ABORT
 */
static void enterMode(modeState_t *state, engineMode_t mode)
{
    /* LLR-MODE-011: the time of a mode starts with its entry */
    state->mode   = mode;
    state->cycles = 0U;
}

/**
 * @brief Goes to MODE_ABORT and stores the reason.
 * @param[in,out] state memory of the engine mode @range Not NULL
 * @param[in] reason reason of the abort @range ABORT_TEST .. ABORT_BAD_MODE
 */
static void abortEngine(modeState_t *state, abortReason_t reason)
{
    /* LLR-MODE-004, LLR-MODE-005, LLR-MODE-010 .. LLR-MODE-013 */
    state->abortReason = reason;
    enterMode(state, MODE_ABORT);
}

/**
 * @brief Does one cycle of a start phase: goes on, ends or aborts it.
 * @param[in,out] state memory of the engine mode @range Not NULL
 * @param[in] itt selected ITT @range See sample_t
 * @param[in] phase end conditions of the phase @range Not NULL
 * @param[in] isDone the aim of the phase is reached @range false, true
 */
static void runStartPhase(modeState_t *state, const sample_t *itt, const startPhase_t *phase, bool isDone)
{
    state->cycles++;

    if ((!itt->isValid) || (itt->value > ITT_START_LIMIT))
    {
        /* LLR-MODE-010 */
        abortEngine(state, ABORT_HOT);
    }
    else if (isDone)
    {
        /* LLR-MODE-006 .. LLR-MODE-009 */
        enterMode(state, phase->nextMode);
    }
    else if (state->cycles >= phase->cyclesMax)
    {
        /* LLR-MODE-011 */
        abortEngine(state, phase->timeoutReason);
    }
    else
    {
        /* The phase goes on */
    }
}

/**
 * @brief Does one cycle of a start phase or of MODE_RUN.
 * @param[in,out] state memory of the engine mode @range Not NULL
 * @param[in] itt selected ITT @range See sample_t
 * @param[in] n2 selected N2, % @range 0.0 .. 130.0
 * @param[in] isTestPassed the overspeed protection passed its test in this start @range false, true
 */
static void runMode(modeState_t *state, const sample_t *itt, float32_t n2, bool isTestPassed)
{
    switch (state->mode)
    {
        case MODE_TEST:
            /* LLR-MODE-006 */
            runStartPhase(state, itt, &testPhase, isTestPassed && (state->cycles >= (TEST_CYCLES_MAX - 1U)));
            break;

        case MODE_CRANK:
            /* LLR-MODE-007 */
            state->ittAtLight = itt->value;
            runStartPhase(state, itt, &crankPhase, n2 >= N2_LIGHT);
            break;

        case MODE_LIGHT:
            /* LLR-MODE-008 */
            runStartPhase(state, itt, &lightPhase, itt->value >= (state->ittAtLight + ITT_LIGHT_RISE));
            break;

        case MODE_ACCEL:
            /* LLR-MODE-009 */
            runStartPhase(state, itt, &accelPhase, n2 >= N2_RUN);
            break;

        case MODE_RUN:
            /* LLR-MODE-012 */
            if (n2 < N2_FLAMEOUT)
            {
                abortEngine(state, ABORT_FLAMEOUT);
            }
            break;

        default:
            /* LLR-MODE-013 */
            abortEngine(state, ABORT_BAD_MODE);
            break;
    }
}

void modeInit(modeState_t *state)
{
    /* LLR-MODE-001 */
    enterMode(state, MODE_OFF);
    state->abortReason = ABORT_NONE;
    state->ittAtLight  = 0.0F;
}

void modeUpdate(modeState_t *state, const sample_t signals[SIGNAL_COUNT], const modeInputs_t *inputs)
{
    const sample_t *itt = &signals[SIGNAL_ITT]; /* Selected ITT @range See sample_t */

    /* LLR-MODE-018: the order of the conditions is their priority */
    if (!inputs->isMasterOn)
    {
        /* LLR-MODE-002 */
        enterMode(state, MODE_OFF);
    }
    else if (state->mode == MODE_OFF)
    {
        /* LLR-MODE-003 */
        if (inputs->isInControl && itt->isValid && (itt->value <= ITT_BEGIN_MAX) && (signals[SIGNAL_N2].value <= N2_BEGIN_MAX))
        {
            state->abortReason = ABORT_NONE;
            enterMode(state, MODE_TEST);
        }
    }
    else if (state->mode == MODE_ABORT)
    {
        /* LLR-MODE-014: only the master switch ends MODE_ABORT */
    }
    else if (inputs->isChannelFailed)
    {
        /* LLR-MODE-004 */
        abortEngine(state, ABORT_NO_CONTROL);
    }
    else if (inputs->isOverspeedTripped && (state->mode != MODE_TEST))
    {
        /* LLR-MODE-005 */
        abortEngine(state, ABORT_OVERSPEED);
    }
    else
    {
        runMode(state, itt, signals[SIGNAL_N2].value, inputs->isTestPassed);
    }
}

void modeTrack(modeState_t *state, const channelData_t *crossData, float32_t itt)
{
    /* LLR-MODE-015 */
    enterMode(state, crossData->mode);
    state->abortReason = crossData->abortReason;

    /* LLR-MODE-016 */
    if (state->mode != MODE_LIGHT)
    {
        state->ittAtLight = itt;
    }
}

modeCommands_t modeGetCommands(engineMode_t mode)
{
    modeCommands_t commands = {false, false, false}; /* Commands of the mode @range See modeCommands_t */

    /* LLR-MODE-017 */
    switch (mode)
    {
        case MODE_CRANK:
            commands.isStarterOn = true;
            break;

        case MODE_LIGHT:
        case MODE_ACCEL:
            commands.isFuelValveOpen = true;
            commands.isIgnitionOn    = true;
            commands.isStarterOn     = true;
            break;

        case MODE_RUN:
            commands.isFuelValveOpen = true;
            break;

        default:
            /* MODE_OFF, MODE_TEST, MODE_ABORT and undefined values: everything is off */
            break;
    }
    return commands;
}
