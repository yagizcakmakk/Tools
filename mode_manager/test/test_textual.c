/**
 * @file  test_textual.c
 * @brief Test cases of the textual requirements LLR-MODE_TXT-001 .. 008.
 *
 * Black box: the tests know the requirements and mode_manager.h, nothing else.
 * A step calls modeManagerUpdate() several times with the same inputs. The mode
 * is read and compared after every single call. Call 0 is modeManagerInit().
 */
#include "test_common.h"

#include <stdint.h>

#define STEPS_MAX 10U

#define NO  false
#define YES true
#define OFF false
#define ON  true

typedef struct
{
    uint32_t  calls;      /* modeManagerUpdate() calls. 0: modeManagerInit() is called instead */
    bool      isMessage;  /* Maintenance message received */
    bool      isOnGround; /* On-ground discrete */
    ecuMode_t expected;   /* Mode after each of these calls */
} step_t;

typedef struct
{
    const char *id;
    const char *requirements;
    const char *purpose;
    step_t      steps[STEPS_MAX];
    size_t      stepCount;
} testCase_t;

/* A series of calls with the same mode */
typedef struct
{
    char      text[TEXT_SIZE];
    ecuMode_t mode;
    uint32_t  first;
    uint32_t  last;
    bool      isEmpty;
} history_t;

#define INIT                                     {0U, false, false, MODE_OPERATIONAL}
#define CALLS(calls, message, onGround, expected) {(calls), (message), (onGround), (expected)}

static const testCase_t testCases[] =
{
    {"TC-MODE_TXT-001", "001, 008", "Açılış modu",
     {INIT}, 1U},

    {"TC-MODE_TXT-002", "003, 008", "Pencerenin ilk çağrısında geçiş",
     {INIT, CALLS(1U, YES, ON, MODE_MAINTENANCE)}, 2U},

    {"TC-MODE_TXT-003", "002, 003", "Pencerenin son çağrısında geçiş (5,00 s)",
     {INIT, CALLS(499U, NO, ON, MODE_OPERATIONAL), CALLS(1U, YES, ON, MODE_MAINTENANCE)}, 3U},

    {"TC-MODE_TXT-004", "002, 005", "Pencereden sonraki ilk çağrıda ret (5,01 s)",
     {INIT, CALLS(500U, NO, ON, MODE_OPERATIONAL), CALLS(1U, YES, ON, MODE_OPERATIONAL)}, 3U},

    {"TC-MODE_TXT-005", "004", "Mesaj var, pin OFF",
     {INIT, CALLS(500U, YES, OFF, MODE_OPERATIONAL)}, 2U},

    {"TC-MODE_TXT-006", "004", "Mesaj yok, pin ON",
     {INIT, CALLS(500U, NO, ON, MODE_OPERATIONAL)}, 2U},

    {"TC-MODE_TXT-007", "004", "Mesaj yok, pin OFF",
     {INIT, CALLS(500U, NO, OFF, MODE_OPERATIONAL)}, 2U},

    {"TC-MODE_TXT-008", "006", "Pin, mesajdan sonra ON oluyor",
     {INIT, CALLS(99U, NO, OFF, MODE_OPERATIONAL), CALLS(1U, YES, OFF, MODE_OPERATIONAL),
      CALLS(400U, NO, ON, MODE_OPERATIONAL)}, 4U},

    {"TC-MODE_TXT-009", "003, 006", "Pin OFF iken gelen mesaj, pin ON iken tekrarlanıyor",
     {INIT, CALLS(99U, NO, OFF, MODE_OPERATIONAL), CALLS(1U, YES, OFF, MODE_OPERATIONAL),
      CALLS(99U, NO, ON, MODE_OPERATIONAL), CALLS(1U, YES, ON, MODE_MAINTENANCE)}, 5U},

    /* All four input combinations while the window is open (calls 2 .. 500) and closed (501 .. 900) */
    {"TC-MODE_TXT-010", "007", "Maintenance modda kalma",
     {INIT, CALLS(1U, YES, ON, MODE_MAINTENANCE),
      CALLS(100U, NO, OFF, MODE_MAINTENANCE), CALLS(100U, NO, ON, MODE_MAINTENANCE),
      CALLS(100U, YES, OFF, MODE_MAINTENANCE), CALLS(199U, YES, ON, MODE_MAINTENANCE),
      CALLS(100U, NO, OFF, MODE_MAINTENANCE), CALLS(100U, NO, ON, MODE_MAINTENANCE),
      CALLS(100U, YES, OFF, MODE_MAINTENANCE), CALLS(100U, YES, ON, MODE_MAINTENANCE)}, 10U},

    /* 24 h = 8640000 calls */
    {"TC-MODE_TXT-011", "005", "Pencere kapandıktan sonra 24 saat mesaj var, pin ON",
     {INIT, CALLS(500U, NO, ON, MODE_OPERATIONAL), CALLS(8640000U, YES, ON, MODE_OPERATIONAL)}, 3U},

    {"TC-MODE_TXT-012", "001, 002", "Maintenance moddayken yeniden açılış",
     {INIT, CALLS(1U, YES, ON, MODE_MAINTENANCE), INIT, CALLS(499U, NO, ON, MODE_OPERATIONAL),
      CALLS(1U, YES, ON, MODE_MAINTENANCE)}, 5U}
};

static void closeSeries(history_t *history)
{
    if (!history->isEmpty)
    {
        const char *separator = (history->text[0] == '\0') ? "" : ", ";

        if (history->first == history->last)
        {
            APPEND(history->text, "%s%s %lu", separator, modeName(history->mode), (unsigned long)history->first);
        }
        else
        {
            APPEND(history->text, "%s%s %lu-%lu", separator, modeName(history->mode), (unsigned long)history->first,
                   (unsigned long)history->last);
        }
        history->isEmpty = true;
    }
}

static void addMode(history_t *history, uint32_t call, ecuMode_t mode)
{
    if ((call == 0U) || (mode != history->mode))
    {
        closeSeries(history);
    }
    if (history->isEmpty)
    {
        history->mode = mode;
        history->first = call;
        history->isEmpty = false;
    }
    history->last = call;
}

static void addInputs(char *text, const step_t *step, uint32_t firstCall)
{
    const char *separator = (text[0] == '\0') ? "" : "; ";

    if (step->calls == 0U)
    {
        APPEND(text, "%sInit", separator);
    }
    else
    {
        APPEND(text, "%s%lu", separator, (unsigned long)firstCall);
        if (step->calls > 1U)
        {
            APPEND(text, "-%lu", (unsigned long)((firstCall + step->calls) - 1U));
        }
        APPEND(text, ": mesaj %s, pin %s", step->isMessage ? "var" : "yok", step->isOnGround ? "ON" : "OFF");
    }
}

static bool runTest(size_t index)
{
    const testCase_t *test = &testCases[index];
    static history_t  expected;
    static history_t  actual;
    char              inputs[TEXT_SIZE] = "";
    bool              isPassed = true;
    uint32_t          call = 0U;
    size_t            i;

    expected.text[0] = '\0';
    expected.isEmpty = true;
    actual = expected;

    for (i = 0U; i < test->stepCount; i++)
    {
        const step_t *step = &test->steps[i];
        uint32_t      n;

        addInputs(inputs, step, call + 1U);
        if (step->calls == 0U)
        {
            call = 0U;
            modeManagerInit();
            addMode(&expected, call, step->expected);
            addMode(&actual, call, modeManagerGetMode());
            isPassed = isPassed && (modeManagerGetMode() == step->expected);
        }
        for (n = 0U; n < step->calls; n++)
        {
            call++;
            modeManagerUpdate(step->isMessage, step->isOnGround);
            addMode(&expected, call, step->expected);
            addMode(&actual, call, modeManagerGetMode());
            isPassed = isPassed && (modeManagerGetMode() == step->expected);
        }
    }
    closeSeries(&expected);
    closeSeries(&actual);
    return printResult(test->id, test->requirements, test->purpose, inputs, expected.text, actual.text, isPassed);
}

int main(int argc, char **argv)
{
    return runTests(argc, argv, COUNT_OF(testCases), runTest);
}
