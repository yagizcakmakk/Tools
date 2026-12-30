/**
 * @file  test_common.c
 * @brief Low-level tests of eec_util.c
 */
#include "eec_util.h"
#include "test.h"

static const tablePoint_t table[3] = {{10.0F, 100.0F}, {20.0F, 200.0F}, {40.0F, 100.0F}};

static void TC_COMMON_001(void)
{
    CHECK(isInRange(-2.0F, -2.0F, 82.0F));
    CHECK(isInRange(40.0F, -2.0F, 82.0F));
    CHECK(isInRange(82.0F, -2.0F, 82.0F));
    CHECK(!isInRange(BELOW(-2.0F), -2.0F, 82.0F));
    CHECK(!isInRange(ABOVE(82.0F), -2.0F, 82.0F));
}

static void TC_COMMON_002(void)
{
    CHECK(!isInRange(NAN, -2.0F, 82.0F));
    CHECK(!isInRange(INFINITY, -2.0F, 82.0F));
    CHECK(!isInRange(-INFINITY, -2.0F, 82.0F));
}

static void TC_COMMON_003(void)
{
    CHECK_NEAR(clampValue(49.0F, 50.0F, 600.0F), 50.0F, 0.0F);
    CHECK_NEAR(clampValue(50.0F, 50.0F, 600.0F), 50.0F, 0.0F);
    CHECK_NEAR(clampValue(300.0F, 50.0F, 600.0F), 300.0F, 0.0F);
    CHECK_NEAR(clampValue(600.0F, 50.0F, 600.0F), 600.0F, 0.0F);
    CHECK_NEAR(clampValue(601.0F, 50.0F, 600.0F), 600.0F, 0.0F);
}

static void TC_COMMON_004(void)
{
    CHECK_NEAR(clampValue(NAN, 50.0F, 600.0F), 50.0F, 0.0F);
    CHECK_NEAR(clampValue(INFINITY, 50.0F, 600.0F), 600.0F, 0.0F);
    CHECK_NEAR(clampValue(-INFINITY, 50.0F, 600.0F), 50.0F, 0.0F);
}

static void TC_COMMON_005(void)
{
    CHECK_NEAR(minValue(1.0F, 2.0F), 1.0F, 0.0F);
    CHECK_NEAR(minValue(2.0F, 1.0F), 1.0F, 0.0F);
    CHECK_NEAR(minValue(3.0F, 3.0F), 3.0F, 0.0F);
    CHECK_NEAR(minValue(-5.0F, 4.0F), -5.0F, 0.0F);
}

static void TC_COMMON_006(void)
{
    CHECK_NEAR(interpolate(table, 3U, 10.0F), 100.0F, 0.0F);
    CHECK_NEAR(interpolate(table, 3U, 12.5F), 125.0F, 0.0F);
    CHECK_NEAR(interpolate(table, 3U, 20.0F), 200.0F, 0.0F);
    CHECK_NEAR(interpolate(table, 3U, 35.0F), 125.0F, 0.0F);
    CHECK_NEAR(interpolate(table, 3U, 40.0F), 100.0F, 0.0F);
}

static void TC_COMMON_007(void)
{
    CHECK_NEAR(interpolate(table, 2U, 5.0F), 100.0F, 0.0F);
    CHECK_NEAR(interpolate(table, 2U, 25.0F), 200.0F, 0.0F);
    CHECK_NEAR(interpolate(table, 3U, -INFINITY), 100.0F, 0.0F);
    CHECK_NEAR(interpolate(table, 2U, INFINITY), 200.0F, 0.0F);
    CHECK_NEAR(interpolate(table, 2U, NAN), 100.0F, 0.0F);
}

static void TC_COMMON_008(void)
{
    faultCounter_t counter = {0U, false};

    for (uint32_t i = 1U; i <= 4U; i++)
    {
        faultCounterUpdate(&counter, true);
        CHECK(counter.count == (20U * i));
        CHECK(!counter.isConfirmed);
    }
    faultCounterUpdate(&counter, true);
    CHECK((counter.count == 100U) && counter.isConfirmed);
    faultCounterUpdate(&counter, true);
    CHECK((counter.count == 100U) && counter.isConfirmed);
}

static void TC_COMMON_009(void)
{
    faultCounter_t counter = {100U, true};

    for (uint32_t i = 1U; i <= 99U; i++)
    {
        faultCounterUpdate(&counter, false);
        CHECK((counter.count == (100U - i)) && counter.isConfirmed);
    }
    faultCounterUpdate(&counter, false);
    CHECK((counter.count == 0U) && !counter.isConfirmed);
    faultCounterUpdate(&counter, false);
    CHECK((counter.count == 0U) && !counter.isConfirmed);
}

static void TC_COMMON_010(void)
{
    faultCounter_t counter = {79U, false};

    faultCounterUpdate(&counter, true);
    CHECK((counter.count == 99U) && !counter.isConfirmed);
    faultCounterUpdate(&counter, false);
    CHECK((counter.count == 98U) && !counter.isConfirmed);
    faultCounterUpdate(&counter, true);
    CHECK((counter.count == 100U) && counter.isConfirmed);
    faultCounterUpdate(&counter, false);
    faultCounterUpdate(&counter, true);
    CHECK((counter.count == 100U) && counter.isConfirmed);

    counter.count       = 80U;
    counter.isConfirmed = false;
    faultCounterUpdate(&counter, true);
    CHECK((counter.count == 100U) && counter.isConfirmed);
}

static void TC_COMMON_011(void)
{
    CHECK_NEAR(maxValue(1.0F, 2.0F), 2.0F, 0.0F);
    CHECK_NEAR(maxValue(2.0F, 1.0F), 2.0F, 0.0F);
    CHECK_NEAR(maxValue(3.0F, 3.0F), 3.0F, 0.0F);
    CHECK_NEAR(maxValue(-5.0F, -4.0F), -4.0F, 0.0F);
}

static void TC_COMMON_012(void)
{
    /* Smallest and largest number of points */
    static const tablePoint_t onePoint[]    = {{10.0F, 7.0F}};
    static const tablePoint_t eightPoints[] = {{0.0F, 0.0F},  {1.0F, 10.0F}, {2.0F, 0.0F},  {3.0F, 30.0F},
                                               {4.0F, -4.0F}, {5.0F, 50.0F}, {6.0F, 60.0F}, {8.0F, 80.0F}};

    CHECK_NEAR(interpolate(onePoint, 1U, 9.0F), 7.0F, 0.0F);
    CHECK_NEAR(interpolate(onePoint, 1U, 10.0F), 7.0F, 0.0F);
    CHECK_NEAR(interpolate(onePoint, 1U, 11.0F), 7.0F, 0.0F);
    CHECK_NEAR(interpolate(eightPoints, 8U, 3.5F), 13.0F, 1.0e-5F);
    CHECK_NEAR(interpolate(eightPoints, 8U, 7.0F), 70.0F, 1.0e-4F);
    CHECK_NEAR(interpolate(eightPoints, 8U, 9.0F), 80.0F, 1.0e-4F);
}

void testCommon(void)
{
    static const testCase_t cases[] = {CASE(TC_COMMON_001), CASE(TC_COMMON_002), CASE(TC_COMMON_003), CASE(TC_COMMON_004),
                                       CASE(TC_COMMON_005), CASE(TC_COMMON_006), CASE(TC_COMMON_007), CASE(TC_COMMON_008),
                                       CASE(TC_COMMON_009), CASE(TC_COMMON_010), CASE(TC_COMMON_011),
                                       CASE(TC_COMMON_012)};

    testRun(cases, COUNT_OF(cases));
}
