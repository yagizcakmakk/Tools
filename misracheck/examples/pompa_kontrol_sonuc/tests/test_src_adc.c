/*
 * Birim testleri: src/adc.c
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
#include "../../pompa_kontrol/src/adc.c"
#undef main
#include "mct.h"

#ifdef MCT_RUN_UNDEFINED
#define MCT_UNDEFINED(f) (f)
#else
#define MCT_UNDEFINED(f) NULL
#endif

MCT_SIZE(ptr, void *, 8U);
MCT_SIZE(0, uint16_t, 2U);
MCT_SIZE(1, uint8_t, 1U);


static void mct_save(void)
{
    mct_use();
}

static void mct_reset(void)
{
}

/* --------------------------------------------------------------------------
 * adc_read (src/adc.c:9)
 */

/* 001 [GECERLI] channel = 0, raw = geçerli
 */
static void mct_test_001(void)
{
    static uint16_t mct_raw[8];
    _Bool mct_ret;

    {
        static const uint16_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_raw, mct_init, sizeof(mct_init));
    }
    mct_ret = adc_read(0U, mct_raw);
    MCT_INT(mct_ret, 1);
    MCT_UINT(mct_raw[0], 100U);
    MCT_UINT(mct_raw[1], 2U);
    MCT_UINT(mct_raw[2], 3U);
}

/* 002 [HATA] channel = 1, raw = NULL
 */
static void mct_test_002(void)
{
    _Bool mct_ret;

    mct_ret = adc_read(1U, NULL);
    MCT_INT(mct_ret, 0);
}

/* 003 [HATA] channel = 255, raw = geçerli
 */
static void mct_test_003(void)
{
    static uint16_t mct_raw[8];
    _Bool mct_ret;

    {
        static const uint16_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_raw, mct_init, sizeof(mct_init));
    }
    mct_ret = adc_read(255U, mct_raw);
    MCT_INT(mct_ret, 0);
    MCT_UINT(mct_raw[0], 1U);
    MCT_UINT(mct_raw[1], 2U);
}

/* 004 [HATA] channel = 4, raw = geçerli
 */
static void mct_test_004(void)
{
    static uint16_t mct_raw[8];
    _Bool mct_ret;

    {
        static const uint16_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_raw, mct_init, sizeof(mct_init));
    }
    mct_ret = adc_read(4U, mct_raw);
    MCT_INT(mct_ret, 0);
    MCT_UINT(mct_raw[0], 1U);
    MCT_UINT(mct_raw[1], 2U);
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
    {"001", "GECERLI", "adc_read", "channel = 0, raw = gecerli", mct_test_001},
    {"002", "HATA", "adc_read", "channel = 1, raw = NULL", mct_test_002},
    {"003", "HATA", "adc_read", "channel = 255, raw = gecerli", mct_test_003},
    {"004", "HATA", "adc_read", "channel = 4, raw = gecerli", mct_test_004},
    {NULL, NULL, NULL, NULL, NULL}
};

int main(int argc, char **argv)
{
    const mct_case_t *t;
    int run = 0;
    int bad = 0;
    int skipped = 0;

    mct_save();
    printf("src/adc.c\n");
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
