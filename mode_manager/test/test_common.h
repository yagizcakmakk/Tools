/**
 * @file  test_common.h
 * @brief Parts that both test programs use.
 *
 * Every result is one line with tab separated fields:
 * test case, requirements, purpose, inputs, expected, actual, PASS or FAIL.
 * run_tests.py turns these lines into the reports.
 */
#ifndef TEST_COMMON_H
#define TEST_COMMON_H

#include "mode_manager.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define COUNT_OF(array) (sizeof(array) / sizeof((array)[0]))
#define TEXT_SIZE       400U

/* Appends a formatted text. A text that is too long is cut. */
#define APPEND(text, ...) \
    (void)snprintf(&(text)[strlen(text)], TEXT_SIZE - strlen(text), __VA_ARGS__)

static const char *modeName(ecuMode_t mode)
{
    return (mode == MODE_OPERATIONAL) ? "Operational" : ((mode == MODE_MAINTENANCE) ? "Maintenance" : "INVALID");
}

static bool printResult(const char *id, const char *requirements, const char *purpose, const char *inputs,
                        const char *expected, const char *actual, bool isPassed)
{
    (void)printf("%s\t%s\t%s\t%s\t%s\t%s\t%s\n", id, requirements, purpose, inputs, expected, actual,
                 isPassed ? "PASS" : "FAIL");
    return isPassed;
}

/**
 * Runs the test case whose number (from 1) is the first argument, or all of them.
 * run_tests.py starts one process per test case, so that no test case can depend
 * on what another one left in the memory.
 */
static int runTests(int argc, char **argv, size_t count, bool (*runTest)(size_t index))
{
    const size_t only = (argc > 1) ? (size_t)strtoul(argv[1], NULL, 10) : 0U;
    size_t       failed = 0U;
    size_t       i;

    if (only > count)
    {
        return 2;
    }
    for (i = 0U; i < count; i++)
    {
        if (((only == 0U) || (only == (i + 1U))) && !runTest(i))
        {
            failed++;
        }
    }
    return (failed == 0U) ? 0 : 1;
}

#endif /* TEST_COMMON_H */
