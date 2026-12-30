/**
 * @file  main.c
 * @brief Runs all test cases. Optional arguments select the level: llr, hlr.
 */
#include <stdio.h>
#include <string.h>

#include "test.h"

static size_t caseCount;
static size_t failedCases;
static size_t checkCount;   /* Checks of the current case */
static size_t failedChecks; /* Failed checks of the current case */

void testCheck(bool isOk, const char *text, const char *file, int line)
{
    checkCount++;
    if (!isOk)
    {
        failedChecks++;
        if (failedChecks <= 5U)
        {
            printf("  %s:%d: %s\n", file, line, text);
        }
    }
}

void testCheckNear(float32_t value, float32_t expected, float32_t tolerance, const char *text, const char *file, int line)
{
    const bool isOk = fabsf(value - expected) <= tolerance;

    testCheck(isOk, text, file, line);
    if (!isOk && (failedChecks <= 5U))
    {
        printf("    is %.6f, expected %.6f +- %.6f\n", (double)value, (double)expected, (double)tolerance);
    }
}

void testReport(const char *text, float32_t value, const char *unit)
{
    printf("  value: %s = %.3f %s\n", text, (double)value, unit);
}

void testRun(const testCase_t *cases, size_t count)
{
    for (size_t i = 0U; i < count; i++)
    {
        char name[32];

        checkCount   = 0U;
        failedChecks = 0U;
        cases[i].run();
        caseCount++;

        /* A case without a check proves nothing */
        if ((failedChecks > 0U) || (checkCount == 0U))
        {
            failedCases++;
        }
        strncpy(name, cases[i].name, sizeof(name) - 1U);
        name[sizeof(name) - 1U] = '\0';
        for (char *c = name; *c != '\0'; c++)
        {
            if (*c == '_')
            {
                *c = '-';
            }
        }
        printf("%s %6lu %s\n", ((failedChecks > 0U) || (checkCount == 0U)) ? "FAIL" : "PASS", (unsigned long)checkCount, name);
    }
}

int main(int argc, char *argv[])
{
    const bool isLlr = (argc < 2) || (strcmp(argv[1], "llr") == 0);
    const bool isHlr = (argc < 2) || (strcmp(argv[1], "hlr") == 0);

    if (isLlr)
    {
        testCommon();
        testSignal();
        testOverspeed();
        testMode();
        testFuel();
        testChannel();
        testApp();
    }
    if (isHlr)
    {
        testHlr();
        testLoop();
    }
    printf("%lu test cases, %lu failed\n", (unsigned long)caseCount, (unsigned long)failedCases);
    return (failedCases == 0U) ? 0 : 1;
}
