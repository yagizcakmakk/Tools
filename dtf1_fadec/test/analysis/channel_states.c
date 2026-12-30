/**
 * @file  channel_states.c
 * @brief Checks HLR-CHN-007 for all states and all input changes of the two channels, not only for the ones of the tests.
 *
 * Both channels call channelDecide() with the data of the last cycle, as the operating software does (ASM-04, ASM-05).
 * State: health, "in control" and "receiving" of both channels. Inputs of a cycle: new health of both channels and the state of
 * both directions of the CCDL. A channel without power is a FAILED channel whose data are not received.
 */
#include <stdio.h>
#include <string.h>

#include "channel_control.h"

#define HEALTH_COUNT 4U
#define STATE_COUNT 256U /* (4 x HEALTH_COUNT)^2 */
#define INPUT_COUNT 64U  /* 4 x HEALTH_COUNT^2 */
#define NO_LIMIT 1000U

typedef struct
{
    channelHealth_t health[2];
    bool            isInControl[2];
    bool            isReceiving[2];
} state_t;

static state_t decode(unsigned number)
{
    state_t state;

    for (unsigned c = 0U; c < 2U; c++)
    {
        state.health[c]      = (channelHealth_t)(number % HEALTH_COUNT);
        state.isInControl[c] = ((number / HEALTH_COUNT) % 2U) != 0U;
        state.isReceiving[c] = ((number / (2U * HEALTH_COUNT)) % 2U) != 0U;
        number /= 4U * HEALTH_COUNT;
    }
    return state;
}

static unsigned encode(const state_t *state)
{
    unsigned number = 0U;

    for (unsigned c = 2U; c-- > 0U;)
    {
        number = (number * 4U * HEALTH_COUNT) + (2U * HEALTH_COUNT * (state->isReceiving[c] ? 1U : 0U))
                 + (HEALTH_COUNT * (state->isInControl[c] ? 1U : 0U)) + (unsigned)state->health[c];
    }
    return number;
}

/* One cycle of both channels */
static unsigned next(unsigned number, unsigned input)
{
    const state_t last = decode(number);
    state_t       new;

    for (unsigned c = 0U; c < 2U; c++)
    {
        const unsigned other = 1U - c;
        const bool     isReceiving = ((input >> c) & 1U) != 0U;
        channelData_t  ownData = {last.health[c], MODE_RUN, 0.0F, last.isInControl[c], last.isReceiving[c], ABORT_NONE};
        eecInputs_t    inputs;

        memset(&inputs, 0, sizeof(inputs));
        inputs.isCrossDataValid = isReceiving;
        inputs.crossData        = (channelData_t){last.health[other], MODE_RUN, 0.0F, last.isInControl[other], last.isReceiving[other], ABORT_NONE};
        inputs.isCrossInControl = last.isInControl[other];
        new.health[c]           = (channelHealth_t)((c == 0U) ? ((input / 4U) % HEALTH_COUNT) : (input / (4U * HEALTH_COUNT)));
        new.isReceiving[c]      = isReceiving;
        new.isInControl[c]      = channelDecide(&ownData, new.health[c], c == 0U, &inputs);
    }
    return encode(&new);
}

static bool isBoth(unsigned number)
{
    const state_t state = decode(number);

    return state.isInControl[0] && state.isInControl[1];
}

static bool isNone(unsigned number)
{
    const state_t state = decode(number);

    return !state.isInControl[0] && !state.isInControl[1];
}

/* Longest run of cycles in which the condition is true. Only inputs that are allowed are used. NO_LIMIT: no end */
static unsigned longestRun(const bool *isReachable, bool (*condition)(unsigned), bool (*isAllowed)(unsigned state, unsigned input))
{
    unsigned length[STATE_COUNT] = {0U};
    unsigned longest             = 0U;
    bool     isChanged           = true;

    while (isChanged && (longest < NO_LIMIT))
    {
        isChanged = false;
        for (unsigned s = 0U; s < STATE_COUNT; s++)
        {
            for (unsigned i = 0U; isReachable[s] && (i < INPUT_COUNT); i++)
            {
                const unsigned n   = next(s, i);
                const unsigned run = (condition(s) ? length[s] : 0U) + 1U;

                if (isAllowed(s, i) && condition(n) && (run > length[n]))
                {
                    length[n] = run;
                    longest   = (run > longest) ? run : longest;
                    isChanged = true;
                }
            }
        }
    }
    return longest;
}

static bool isAnyInput(unsigned state, unsigned input)
{
    (void)state;
    (void)input;
    return true;
}

/* The CCDL works in this cycle and in the last one */
static bool isLinkOk(unsigned state, unsigned input)
{
    const state_t last = decode(state);

    return ((input % 4U) == 3U) && last.isReceiving[0] && last.isReceiving[1];
}

static bool isConstant(unsigned state, unsigned input)
{
    const state_t last = decode(state);
    const state_t new  = decode(next(state, input));

    return (memcmp(last.health, new.health, sizeof(last.health)) == 0) && (last.isReceiving[0] == new.isReceiving[0])
           && (last.isReceiving[1] == new.isReceiving[1]);
}

static bool isGoodA(unsigned state, unsigned input)
{
    return (decode(state).health[0] != HEALTH_FAILED) && (((input / 4U) % HEALTH_COUNT) != (unsigned)HEALTH_FAILED);
}

static bool isGoodB(unsigned state, unsigned input)
{
    return (decode(state).health[1] != HEALTH_FAILED) && ((input / (4U * HEALTH_COUNT)) != (unsigned)HEALTH_FAILED);
}

int main(void)
{
    const state_t powerUp                  = {{HEALTH_FAILED, HEALTH_FAILED}, {false, false}, {false, false}};
    bool          isReachable[STATE_COUNT] = {false};
    unsigned      stack[STATE_COUNT];
    unsigned      depth = 0U;
    unsigned      count = 0U;
    unsigned      both;
    unsigned      bothConstant;
    unsigned      bothLinkOk;
    unsigned      none;

    stack[depth++]                = encode(&powerUp);
    isReachable[encode(&powerUp)] = true;
    while (depth > 0U)
    {
        const unsigned s = stack[--depth];

        count++;
        for (unsigned i = 0U; i < INPUT_COUNT; i++)
        {
            const unsigned n = next(s, i);

            if (!isReachable[n])
            {
                isReachable[n] = true;
                stack[depth++] = n;
            }
        }
    }
    both         = longestRun(isReachable, isBoth, isAnyInput);
    bothConstant = longestRun(isReachable, isBoth, isConstant);
    bothLinkOk   = longestRun(isReachable, isBoth, isLinkOk);
    none         = longestRun(isReachable, isNone, isGoodA);
    none         = (longestRun(isReachable, isNone, isGoodB) > none) ? longestRun(isReachable, isNone, isGoodB) : none;

    printf("States that can be reached from power-up: %u, transitions checked: %u\n", count, count * INPUT_COUNT);
    printf("Longest time with both channels in control, CCDL works: %u cycles (limit 0)\n", bothLinkOk);
    printf("Longest time with both channels in control, any fault and any change: %u cycles (limit 3)\n", both);
    printf("Longest time with both channels in control, steady faults: %u cycles\n", bothConstant);
    printf("Longest time without a channel in control, one channel is never FAILED: %u cycles (limit 2)\n", none);
    return ((bothLinkOk == 0U) && (both <= 3U) && (none <= 2U)) ? 0 : 1;
}
