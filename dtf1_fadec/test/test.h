/**
 * @file  test.h
 * @brief Minimal test harness. Every test case prints one line: result, number of checks, identification.
 */
#ifndef TEST_H
#define TEST_H

#include <math.h>
#include <stddef.h>
#include <string.h>

#include "eec_types.h"

/* One test case. The name of the function is its identification: TC_FUEL_003 is test case TC-FUEL-003 of the SVCP */
typedef struct
{
    const char *name;
    void (*run)(void);
} testCase_t;

#define CASE(function) {#function, function}
#define COUNT_OF(array) (sizeof(array) / sizeof((array)[0]))

/* The condition has to be true */
#define CHECK(condition) testCheck((condition), #condition, __FILE__, __LINE__)
/* The value has to be within the tolerance of the expected value */
#define CHECK_NEAR(value, expected, tolerance) testCheckNear((value), (expected), (tolerance), #value, __FILE__, __LINE__)

void testCheck(bool isOk, const char *text, const char *file, int line);
void testCheckNear(float32_t value, float32_t expected, float32_t tolerance, const char *text, const char *file, int line);
/* Prints a measured value for the verification report */
void testReport(const char *text, float32_t value, const char *unit);
void testRun(const testCase_t *cases, size_t count);

/* Next representable number above and below */
#define ABOVE(value) nextafterf((value), INFINITY)
#define BELOW(value) nextafterf((value), -INFINITY)

/* Test files */
void testCommon(void);
void testSignal(void);
void testOverspeed(void);
void testMode(void);
void testFuel(void);
void testChannel(void);
void testApp(void);
void testHlr(void);
void testLoop(void);

#endif /* TEST_H */
