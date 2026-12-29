/**
 * @file  test_pseudocode.c
 * @brief Test cases of the pseudocode requirements LLR-MODE_PSC-001 .. 003.
 *
 * White box: the pseudocode names currentMode and callCount, so every test case
 * sets both, calls one function once and compares both. mode_manager.c is
 * included to reach these static variables without changing it.
 *
 * Rules for choosing the test cases: every statement, both results of every IF,
 * every condition on its own (MC/DC), both sides of the limit in a comparison,
 * and the largest value of the counter as robustness case. Where nothing may be
 * assigned, the variable starts with the value that a wrong assignment would change.
 */
#include "mode_manager.c"
#include "test_common.h"

typedef enum
{
    INIT = 0,
    UPDATE,
    GET_MODE
} function_t;

typedef struct
{
    uint16_t  callCount;
    ecuMode_t currentMode;
} state_t;

typedef struct
{
    const char *id;
    const char *requirement;
    const char *purpose;
    function_t  function;
    bool        isMessage;  /* Only for UPDATE */
    bool        isOnGround; /* Only for UPDATE */
    state_t     before;
    state_t     after;
} testCase_t;

#define NO  false
#define YES true
#define OFF false
#define ON  true

static const testCase_t testCases[] =
{
    {"TC-MODE_PSC-001", "001", "İki atama", INIT, NO, OFF,
     {500U, MODE_MAINTENANCE}, {0U, MODE_OPERATIONAL}},

    {"TC-MODE_PSC-002", "002", "İki IF de TRUE", UPDATE, YES, ON,
     {0U, MODE_OPERATIONAL}, {1U, MODE_MAINTENANCE}},

    {"TC-MODE_PSC-003", "002", "MC/DC: pin tek başına FALSE", UPDATE, YES, OFF,
     {0U, MODE_OPERATIONAL}, {1U, MODE_OPERATIONAL}},

    {"TC-MODE_PSC-004", "002", "MC/DC: mesaj tek başına FALSE", UPDATE, NO, ON,
     {0U, MODE_OPERATIONAL}, {1U, MODE_OPERATIONAL}},

    {"TC-MODE_PSC-005", "002", "İkinci IF FALSE: mod atanmaz", UPDATE, NO, OFF,
     {0U, MODE_MAINTENANCE}, {1U, MODE_MAINTENANCE}},

    {"TC-MODE_PSC-006", "002", "Sınır: birinci IF'in TRUE olduğu son değer", UPDATE, YES, ON,
     {499U, MODE_OPERATIONAL}, {500U, MODE_MAINTENANCE}},

    {"TC-MODE_PSC-007", "002", "Sınır: birinci IF'in FALSE olduğu ilk değer", UPDATE, YES, ON,
     {500U, MODE_OPERATIONAL}, {500U, MODE_OPERATIONAL}},

    {"TC-MODE_PSC-008", "002", "Birinci IF FALSE: mod atanmaz", UPDATE, NO, OFF,
     {500U, MODE_MAINTENANCE}, {500U, MODE_MAINTENANCE}},

    {"TC-MODE_PSC-009", "002", "Sayacın en büyük değeri", UPDATE, YES, ON,
     {65535U, MODE_OPERATIONAL}, {65535U, MODE_OPERATIONAL}},

    {"TC-MODE_PSC-010", "003", "Dönüş değeri Operational", GET_MODE, NO, OFF,
     {0U, MODE_OPERATIONAL}, {0U, MODE_OPERATIONAL}},

    {"TC-MODE_PSC-011", "003", "Dönüş değeri Maintenance", GET_MODE, NO, OFF,
     {0U, MODE_MAINTENANCE}, {0U, MODE_MAINTENANCE}}
};

static void addState(char *text, const state_t *state)
{
    APPEND(text, "callCount %lu, currentMode %s", (unsigned long)state->callCount, modeName(state->currentMode));
}

static bool runTest(size_t index)
{
    const testCase_t *test = &testCases[index];
    char              inputs[TEXT_SIZE] = "";
    char              expected[TEXT_SIZE] = "";
    char              actual[TEXT_SIZE] = "";
    ecuMode_t         returned = test->after.currentMode;
    state_t           after;

    callCount = test->before.callCount;
    currentMode = test->before.currentMode;

    addState(inputs, &test->before);
    if (test->function == INIT)
    {
        modeManagerInit();
    }
    else if (test->function == UPDATE)
    {
        APPEND(inputs, "; mesaj %s, pin %s", test->isMessage ? "var" : "yok", test->isOnGround ? "ON" : "OFF");
        modeManagerUpdate(test->isMessage, test->isOnGround);
    }
    else
    {
        returned = modeManagerGetMode();
        APPEND(expected, "dönüş %s, ", modeName(test->after.currentMode));
        APPEND(actual, "dönüş %s, ", modeName(returned));
    }

    after.callCount = callCount;
    after.currentMode = currentMode;
    addState(expected, &test->after);
    addState(actual, &after);
    return printResult(test->id, test->requirement, test->purpose, inputs, expected, actual,
                       (after.callCount == test->after.callCount) && (after.currentMode == test->after.currentMode) &&
                           (returned == test->after.currentMode));
}

int main(int argc, char **argv)
{
    return runTests(argc, argv, COUNT_OF(testCases), runTest);
}
