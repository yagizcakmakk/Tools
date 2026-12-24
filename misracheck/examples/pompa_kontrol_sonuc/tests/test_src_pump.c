/*
 * Birim testleri: src/pump.c
 * misracheck 1.0.0 tarafından üretildi.
 *
 * Beklenen değerler kodun bugünkü davranışından, C99 kurallarına göre hesaplandı.
 * Testler bir değişikliğin davranışı bozup bozmadığını gösterir; davranışın gereksinime
 * uygun olup olmadığını siz gözden geçirmelisiniz.
 * 
 * GECERLI  : olağan girdi, hata beklenmez
 * HATA     : geçersiz girdi ya da başarısız alt çağrı; fonksiyonun bildirmesi gereken hata sınanır
 * SESSIZ   : geçersiz girdi, ama fonksiyon hata bildirmiyor; gözden geçirilmeli
 * TANIMSIZ : bu girdide davranış tanımsızdır, beklenen sonuç yoktur ve test çalıştırılmaz
 */

#define main mct_application_main    /* programın kendi main'i */
#include "../../pompa_kontrol/src/pump.c"
#undef main
#include "mct.h"

#ifdef MCT_RUN_UNDEFINED
#define MCT_UNDEFINED(f) (f)
#else
#define MCT_UNDEFINED(f) NULL
#endif

MCT_SIZE(ptr, void *, 8U);
MCT_SIZE(0, pk_status_t, 4U);
MCT_SIZE(1, pump_state_t, 4U);
MCT_SIZE(2, uint32_t, 4U);
MCT_SIZE(3, uint8_t, 1U);


static void mct_save(void)
{
    mct_use();
}

static void mct_reset(void)
{
}

/* --------------------------------------------------------------------------
 * pump_step (src/pump.c:9)
 */

/* 001 [GECERLI] state = geçerli, mbar = 0
 */
static void mct_test_001(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_ret = pump_step(mct_state, 0U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_STARTING);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_state[2], PUMP_STOPPED);
}

/* 002 [GECERLI] state = geçerli, state[0] = PUMP_RUNNING, mbar = 9000
 */
static void mct_test_002(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_state[0] = PUMP_RUNNING;
    mct_ret = pump_step(mct_state, 9000U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_state[2], PUMP_STOPPED);
}

/* 003 [SESSIZ] state = geçerli, state[0] = (pump_state_t)4, mbar = 4294967295
 */
static void mct_test_003(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_state[0] = (pump_state_t)4;
    mct_ret = pump_step(mct_state, 4294967295U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_FAULT);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_state[2], PUMP_STOPPED);
}

/* 004 [HATA] state = NULL, mbar = 1
 */
static void mct_test_004(void)
{
    pk_status_t mct_ret;

    mct_ret = pump_step(NULL, 1U);
    MCT_INT(mct_ret, PK_ERR_NULL);
}

/* 005 [GECERLI] state = geçerli, mbar = 9000
 */
static void mct_test_005(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_ret = pump_step(mct_state, 9000U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
}

/* 006 [GECERLI] state = geçerli, state[0] = PUMP_RUNNING, mbar = 1
 */
static void mct_test_006(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_state[0] = PUMP_RUNNING;
    mct_ret = pump_step(mct_state, 1U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_RUNNING);
    MCT_INT(mct_state[1], PUMP_STOPPED);
}

/* 007 [HATA] state = geçerli, state[0] = (pump_state_t)4, mbar = 1
 */
static void mct_test_007(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_state[0] = (pump_state_t)4;
    mct_ret = pump_step(mct_state, 1U);
    MCT_INT(mct_ret, PK_ERR_RANGE);
    MCT_INT(mct_state[0], (pump_state_t)4);
    MCT_INT(mct_state[1], PUMP_STOPPED);
}

/* 008 [GECERLI] state = geçerli, mbar = 2000
 */
static void mct_test_008(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_ret = pump_step(mct_state, 2000U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
}

/* 009 [GECERLI] state = geçerli, state[0] = PUMP_STARTING, mbar = 1
 */
static void mct_test_009(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_state[0] = PUMP_STARTING;
    mct_ret = pump_step(mct_state, 1U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_RUNNING);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_state[2], PUMP_STOPPED);
}

/* 010 [GECERLI] state = geçerli, state[0] = PUMP_FAULT, mbar = 1
 */
static void mct_test_010(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_state[0] = PUMP_FAULT;
    mct_ret = pump_step(mct_state, 1U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_FAULT);
    MCT_INT(mct_state[1], PUMP_STOPPED);
}

/* 011 [GECERLI] state = geçerli, state[0] = PUMP_RUNNING, mbar = 6000
 */
static void mct_test_011(void)
{
    static pump_state_t mct_state[8];
    pk_status_t mct_ret;

    mct_state[0] = PUMP_RUNNING;
    mct_ret = pump_step(mct_state, 6000U);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_state[2], PUMP_STOPPED);
}

/* --------------------------------------------------------------------------
 * pump_duty (src/pump.c:52)
 */

/* 012 [GECERLI] mbar = 4294967295
 */
static void mct_test_012(void)
{
    uint8_t mct_ret;

    mct_ret = pump_duty(4294967295U);
    MCT_UINT(mct_ret, 0U);
}

/* 013 [GECERLI] mbar = 0
 */
static void mct_test_013(void)
{
    uint8_t mct_ret;

    mct_ret = pump_duty(0U);
    MCT_UINT(mct_ret, 100U);
}

/* 014 [GECERLI] mbar = 2000
 */
static void mct_test_014(void)
{
    uint8_t mct_ret;

    mct_ret = pump_duty(2000U);
    MCT_UINT(mct_ret, 100U);
}

/* 015 [GECERLI] mbar = 6000
 */
static void mct_test_015(void)
{
    uint8_t mct_ret;

    mct_ret = pump_duty(6000U);
    MCT_UINT(mct_ret, 0U);
}

typedef struct
{
    const char *id;
    const char *group;
    const char *function;
    const char *inputs;
    void (*run)(void);
} mct_case_t;

static const mct_case_t mct_cases[] =
{
    {"001", "GECERLI", "pump_step", "state = gecerli, mbar = 0", mct_test_001},
    {"002", "GECERLI", "pump_step", "state = gecerli, state[0] = PUMP_RUNNING, mbar = 9000", mct_test_002},
    {"003", "SESSIZ", "pump_step", "state = gecerli, state[0] = (pump_state_t)4, mbar = 4294967295", mct_test_003},
    {"004", "HATA", "pump_step", "state = NULL, mbar = 1", mct_test_004},
    {"005", "GECERLI", "pump_step", "state = gecerli, mbar = 9000", mct_test_005},
    {"006", "GECERLI", "pump_step", "state = gecerli, state[0] = PUMP_RUNNING, mbar = 1", mct_test_006},
    {"007", "HATA", "pump_step", "state = gecerli, state[0] = (pump_state_t)4, mbar = 1", mct_test_007},
    {"008", "GECERLI", "pump_step", "state = gecerli, mbar = 2000", mct_test_008},
    {"009", "GECERLI", "pump_step", "state = gecerli, state[0] = PUMP_STARTING, mbar = 1", mct_test_009},
    {"010", "GECERLI", "pump_step", "state = gecerli, state[0] = PUMP_FAULT, mbar = 1", mct_test_010},
    {"011", "GECERLI", "pump_step", "state = gecerli, state[0] = PUMP_RUNNING, mbar = 6000", mct_test_011},
    {"012", "GECERLI", "pump_duty", "mbar = 4294967295", mct_test_012},
    {"013", "GECERLI", "pump_duty", "mbar = 0", mct_test_013},
    {"014", "GECERLI", "pump_duty", "mbar = 2000", mct_test_014},
    {"015", "GECERLI", "pump_duty", "mbar = 6000", mct_test_015},
    {NULL, NULL, NULL, NULL, NULL}
};

int main(int argc, char **argv)
{
    const mct_case_t *t;
    int run = 0;
    int bad = 0;
    int skipped = 0;

    mct_save();
    printf("src/pump.c\n");
    for (t = mct_cases; t->id != NULL; t++)
    {
        if ((argc > 1) && (strcmp(argv[1], t->id) != 0))
        {
            continue;
        }
        if ((t->id[0] == 'U') && ((argc < 2) || (t->run == NULL)))
        {
            printf("[SKIP] %s [%s] %s: %s (calistirilmadi, davranis tanimsiz)\n", t->id, t->group, t->function, t->inputs);
            skipped++;
            continue;
        }
        printf("[RUN ] %s [%s] %s: %s\n", t->id, t->group, t->function, t->inputs);
        (void)fflush(stdout);
        mct_reset();
        mct_failed = 0;
        t->run();
        run++;
        if (mct_failed != 0)
        {
            bad++;
        }
        printf("[%s] %s\n", (mct_failed != 0) ? "FAIL" : " OK ", t->id);
        (void)fflush(stdout);
    }
    printf("TOTAL run=%d passed=%d failed=%d skipped=%d\n", run, run - bad, bad, skipped);
    return (bad != 0) ? EXIT_FAILURE : EXIT_SUCCESS;
}
