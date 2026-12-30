/**
 * @file  test_channel.c
 * @brief Low-level tests of channel_control.c
 */
#include "channel_control.h"
#include "test.h"

/* Decision for one combination. The source that must not be used always says the opposite */
static bool decide(bool isChannelA, bool isLinkOk, channelHealth_t own, channelHealth_t other, bool isOwnActive, bool isOtherActive)
{
    channelData_t ownData = {own, MODE_RUN, 300.0F, isOwnActive, true, ABORT_NONE};
    eecInputs_t   inputs;

    memset(&inputs, 0, sizeof(inputs));
    inputs.crossData        = (channelData_t){other, MODE_RUN, 300.0F, isLinkOk ? isOtherActive : !isOtherActive, true, ABORT_NONE};
    inputs.isCrossDataValid = isLinkOk;
    inputs.isCrossInControl = isLinkOk ? !isOtherActive : isOtherActive;
    return channelDecide(&ownData, own, isChannelA, &inputs);
}

static void TC_CHANNEL_001(void)
{
    CHECK(channelFindHealth(0U) == HEALTH_GOOD);
    for (uint32_t bit = 0U; bit < 24U; bit++)
    {
        const bool isFailed   = (bit == 10U) || (bit == 11U) || (bit == 22U);
        const bool isDegraded = (bit <= 8U) && ((bit % 2U) == 0U);
        const channelHealth_t health = isFailed ? HEALTH_FAILED : (isDegraded ? HEALTH_DEGRADED : HEALTH_GOOD);

        CHECK(channelFindHealth((uint32_t)1U << bit) == ((bit == 23U) ? HEALTH_VALVE_FAULT : health));
    }
}

static void TC_CHANNEL_002(void)
{
    /* HEALTH_FAILED wins */
    CHECK(channelFindHealth(0x00800555U) == HEALTH_FAILED);
    CHECK(channelFindHealth(0x00C00000U) == HEALTH_FAILED);
    /* The fuel valve is worse than all own sensors together */
    CHECK(channelFindHealth(0x00800155U) == HEALTH_VALVE_FAULT);
    CHECK(channelFindHealth(0x00000155U) == HEALTH_DEGRADED);
    /* All bits without influence */
    CHECK(channelFindHealth(0x003FF2AAU) == HEALTH_GOOD);
}

static void TC_CHANNEL_003(void)
{
    for (uint32_t i = 0U; i < 64U; i++)
    {
        const bool            isLinkOk = (i & 1U) != 0U;
        const bool            isOwn    = (i & 2U) != 0U;
        const bool            isOther  = (i & 4U) != 0U;
        const bool            isA      = (i & 8U) != 0U;
        const channelHealth_t other    = (channelHealth_t)(i >> 4U);

        CHECK(!decide(isA, isLinkOk, HEALTH_FAILED, other, isOwn, isOther));
    }
}

static void TC_CHANNEL_004(void)
{
    /* The health in this cycle counts, not only the one of the last cycle */
    channelData_t ownData = {HEALTH_GOOD, MODE_RUN, 300.0F, true, true, ABORT_NONE};
    eecInputs_t   inputs;

    memset(&inputs, 0, sizeof(inputs));
    inputs.isCrossDataValid = true;
    inputs.crossData        = (channelData_t){HEALTH_DEGRADED, MODE_RUN, 300.0F, false, true, ABORT_NONE};
    CHECK(channelDecide(&ownData, HEALTH_GOOD, true, &inputs));
    CHECK(!channelDecide(&ownData, HEALTH_FAILED, true, &inputs));
}

static void TC_CHANNEL_005(void)
{
    for (uint32_t i = 0U; i < 8U; i++)
    {
        const bool isOwn   = (i & 1U) != 0U;
        const bool isOther = (i & 2U) != 0U;
        const bool isA     = (i & 4U) != 0U;

        CHECK(decide(isA, true, HEALTH_GOOD, HEALTH_DEGRADED, isOwn, isOther));
        CHECK(decide(isA, true, HEALTH_GOOD, HEALTH_FAILED, isOwn, isOther));
        CHECK(decide(isA, true, HEALTH_DEGRADED, HEALTH_FAILED, isOwn, isOther));
        CHECK(!decide(isA, true, HEALTH_DEGRADED, HEALTH_GOOD, isOwn, isOther));
        CHECK(decide(isA, true, HEALTH_DEGRADED, HEALTH_VALVE_FAULT, isOwn, isOther));
        CHECK(decide(isA, true, HEALTH_VALVE_FAULT, HEALTH_FAILED, isOwn, isOther));
        CHECK(!decide(isA, true, HEALTH_VALVE_FAULT, HEALTH_DEGRADED, isOwn, isOther));
    }
}

static void TC_CHANNEL_006(void)
{
    /* Same health, CCDL in order. Columns: own channel in control, other channel in control */
    CHECK(decide(true, true, HEALTH_GOOD, HEALTH_GOOD, false, false));
    CHECK(!decide(true, true, HEALTH_GOOD, HEALTH_GOOD, false, true));
    CHECK(decide(true, true, HEALTH_GOOD, HEALTH_GOOD, true, false));
    CHECK(decide(true, true, HEALTH_DEGRADED, HEALTH_DEGRADED, true, true));
    CHECK(!decide(false, true, HEALTH_GOOD, HEALTH_GOOD, false, false));
    CHECK(!decide(false, true, HEALTH_GOOD, HEALTH_GOOD, false, true));
    CHECK(decide(false, true, HEALTH_GOOD, HEALTH_GOOD, true, false));
    CHECK(!decide(false, true, HEALTH_DEGRADED, HEALTH_DEGRADED, true, true));
    CHECK(decide(false, true, HEALTH_VALVE_FAULT, HEALTH_VALVE_FAULT, true, false));
    CHECK(!decide(true, true, HEALTH_VALVE_FAULT, HEALTH_VALVE_FAULT, false, true));
}

static void TC_CHANNEL_007(void)
{
    /* CCDL not in order: the wired discrete counts, the health of the other channel is not known */
    static const channelHealth_t healths[] = {HEALTH_GOOD, HEALTH_DEGRADED, HEALTH_VALVE_FAULT, HEALTH_FAILED};

    for (uint32_t i = 0U; i < 4U; i++)
    {
        CHECK(decide(true, false, HEALTH_DEGRADED, healths[i], false, false));
        CHECK(!decide(true, false, HEALTH_DEGRADED, healths[i], false, true));
        CHECK(decide(true, false, HEALTH_DEGRADED, healths[i], true, false));
        CHECK(decide(true, false, HEALTH_DEGRADED, healths[i], true, true));
        CHECK(decide(false, false, HEALTH_DEGRADED, healths[i], false, false));
        CHECK(!decide(false, false, HEALTH_DEGRADED, healths[i], false, true));
        CHECK(decide(false, false, HEALTH_DEGRADED, healths[i], true, false));
        CHECK(!decide(false, false, HEALTH_DEGRADED, healths[i], true, true));
    }
}

static void TC_CHANNEL_008(void)
{
    /* One-way failure: this channel receives valid data, but the other one does not. A better own health must not count */
    channelData_t ownData = {HEALTH_GOOD, MODE_RUN, 300.0F, false, true, ABORT_NONE};
    eecInputs_t   inputs;

    memset(&inputs, 0, sizeof(inputs));
    inputs.isCrossDataValid = true;
    inputs.isCrossInControl = true;
    inputs.crossData        = (channelData_t){HEALTH_DEGRADED, MODE_RUN, 300.0F, false, false, ABORT_NONE};
    CHECK(!channelDecide(&ownData, HEALTH_GOOD, false, &inputs));
    CHECK(!channelDecide(&ownData, HEALTH_GOOD, true, &inputs));
    inputs.isCrossInControl = false;
    CHECK(channelDecide(&ownData, HEALTH_GOOD, false, &inputs));
    /* The data say "receiving", but they are not valid */
    inputs.isCrossDataValid      = false;
    inputs.isCrossInControl      = true;
    inputs.crossData.isReceiving = true;
    CHECK(!channelDecide(&ownData, HEALTH_GOOD, false, &inputs));
}

void testChannel(void)
{
    static const testCase_t cases[] = {CASE(TC_CHANNEL_001), CASE(TC_CHANNEL_002), CASE(TC_CHANNEL_003), CASE(TC_CHANNEL_004),
                                       CASE(TC_CHANNEL_005), CASE(TC_CHANNEL_006), CASE(TC_CHANNEL_007), CASE(TC_CHANNEL_008)};

    testRun(cases, COUNT_OF(cases));
}
