/*
 * Birim testleri: src/sensor.c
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
#include "../../pompa_kontrol/src/sensor.c"
#undef main
#include "mct.h"

#ifdef MCT_RUN_UNDEFINED
#define MCT_UNDEFINED(f) (f)
#else
#define MCT_UNDEFINED(f) NULL
#endif

MCT_SIZE(ptr, void *, 8U);
MCT_SIZE(0, pk_status_t, 4U);
MCT_SIZE(1, uint32_t, 4U);
MCT_SIZE(2, uint8_t, 1U);

/* vekil (stub) fonksiyonlar: başka dosyalardaki fonksiyonların yerine geçer */
static int mct_calls_adc_read;
static uint8_t mct_arg_adc_read_0;
static uint16_t mct_out_adc_read_1;
static _Bool mct_ret_adc_read;
_Bool adc_read(uint8_t a0, uint16_t *a1)
{
    mct_calls_adc_read++;
    mct_arg_adc_read_0 = a0;
    (void)a1;
    if (a1 != NULL)
    {
        *a1 = mct_out_adc_read_1;
    }
    return mct_ret_adc_read;
}


static void mct_save(void)
{
    mct_use();
}

static void mct_reset(void)
{
    mct_calls_adc_read = 0;
    (void)memset(&mct_out_adc_read_1, 0, sizeof(mct_out_adc_read_1));
    (void)memset(&mct_ret_adc_read, 0, sizeof(mct_ret_adc_read));
}

/* --------------------------------------------------------------------------
 * sensor_read_mbar (src/sensor.c:11)
 */

/* 001 [GECERLI] channel = 0, mbar = geçerli, adc_read() = 1
 */
static void mct_test_001(void)
{
    static uint32_t mct_mbar[8];
    pk_status_t mct_ret;

    {
        static const uint32_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_mbar, mct_init, sizeof(mct_init));
    }
    mct_ret_adc_read = 1;
    mct_out_adc_read_1 = 1U;
    mct_ret = sensor_read_mbar(0U, mct_mbar);
    MCT_INT(mct_ret, PK_OK);
    MCT_UINT(mct_mbar[0], 2U);
    MCT_UINT(mct_mbar[1], 2U);
    MCT_UINT(mct_mbar[2], 3U);
    MCT_INT(mct_calls_adc_read, 1);
    MCT_UINT(mct_arg_adc_read_0, 0U);
}

/* 002 [HATA] channel = 255, mbar = geçerli, adc_read() = 1
 */
static void mct_test_002(void)
{
    static uint32_t mct_mbar[8];
    pk_status_t mct_ret;

    {
        static const uint32_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_mbar, mct_init, sizeof(mct_init));
    }
    mct_ret_adc_read = 1;
    mct_out_adc_read_1 = 1U;
    mct_ret = sensor_read_mbar(255U, mct_mbar);
    MCT_INT(mct_ret, PK_ERR_RANGE);
    MCT_UINT(mct_mbar[0], 1U);
    MCT_UINT(mct_mbar[1], 2U);
    MCT_INT(mct_calls_adc_read, 0);
}

/* 003 [HATA] channel = 1, mbar = geçerli, adc_read() = 1, adc_read():*raw = 65535
 */
static void mct_test_003(void)
{
    static uint32_t mct_mbar[8];
    pk_status_t mct_ret;

    {
        static const uint32_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_mbar, mct_init, sizeof(mct_init));
    }
    mct_ret_adc_read = 1;
    mct_out_adc_read_1 = 65535U;
    mct_ret = sensor_read_mbar(1U, mct_mbar);
    MCT_INT(mct_ret, PK_ERR_SENSOR);
    MCT_UINT(mct_mbar[0], 1U);
    MCT_UINT(mct_mbar[1], 2U);
    MCT_INT(mct_calls_adc_read, 1);
    MCT_UINT(mct_arg_adc_read_0, 1U);
}

/* 004 [HATA] channel = 1, mbar = NULL, adc_read() = 1
 */
static void mct_test_004(void)
{
    pk_status_t mct_ret;

    mct_ret_adc_read = 1;
    mct_out_adc_read_1 = 1U;
    mct_ret = sensor_read_mbar(1U, NULL);
    MCT_INT(mct_ret, PK_ERR_NULL);
    MCT_INT(mct_calls_adc_read, 0);
}

/* 005 [GECERLI] channel = 1, mbar = geçerli, adc_read() = 1, adc_read():*raw = 4095
 */
static void mct_test_005(void)
{
    static uint32_t mct_mbar[8];
    pk_status_t mct_ret;

    {
        static const uint32_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_mbar, mct_init, sizeof(mct_init));
    }
    mct_ret_adc_read = 1;
    mct_out_adc_read_1 = 4095U;
    mct_ret = sensor_read_mbar(1U, mct_mbar);
    MCT_INT(mct_ret, PK_OK);
    MCT_UINT(mct_mbar[0], 10000U);
    MCT_UINT(mct_mbar[1], 2U);
    MCT_UINT(mct_mbar[2], 3U);
    MCT_INT(mct_calls_adc_read, 1);
    MCT_UINT(mct_arg_adc_read_0, 1U);
}

/* 006 [HATA] channel = 1, mbar = geçerli, adc_read() = 0
 */
static void mct_test_006(void)
{
    static uint32_t mct_mbar[8];
    pk_status_t mct_ret;

    {
        static const uint32_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_mbar, mct_init, sizeof(mct_init));
    }
    mct_ret_adc_read = 0;
    mct_out_adc_read_1 = 1U;
    mct_ret = sensor_read_mbar(1U, mct_mbar);
    MCT_INT(mct_ret, PK_ERR_SENSOR);
    MCT_UINT(mct_mbar[0], 1U);
    MCT_UINT(mct_mbar[1], 2U);
    MCT_INT(mct_calls_adc_read, 1);
    MCT_UINT(mct_arg_adc_read_0, 1U);
}

/* 007 [HATA] channel = 4, mbar = geçerli, adc_read() = 1
 */
static void mct_test_007(void)
{
    static uint32_t mct_mbar[8];
    pk_status_t mct_ret;

    {
        static const uint32_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_mbar, mct_init, sizeof(mct_init));
    }
    mct_ret_adc_read = 1;
    mct_out_adc_read_1 = 1U;
    mct_ret = sensor_read_mbar(4U, mct_mbar);
    MCT_INT(mct_ret, PK_ERR_RANGE);
    MCT_UINT(mct_mbar[0], 1U);
    MCT_UINT(mct_mbar[1], 2U);
    MCT_INT(mct_calls_adc_read, 0);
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
    {"001", "GECERLI", "sensor_read_mbar", "channel = 0, mbar = gecerli, adc_read() = 1", mct_test_001},
    {"002", "HATA", "sensor_read_mbar", "channel = 255, mbar = gecerli, adc_read() = 1", mct_test_002},
    {"003", "HATA", "sensor_read_mbar", "channel = 1, mbar = gecerli, adc_read() = 1, adc_read():*raw = 65535", mct_test_003},
    {"004", "HATA", "sensor_read_mbar", "channel = 1, mbar = NULL, adc_read() = 1", mct_test_004},
    {"005", "GECERLI", "sensor_read_mbar", "channel = 1, mbar = gecerli, adc_read() = 1, adc_read():*raw = 4095", mct_test_005},
    {"006", "HATA", "sensor_read_mbar", "channel = 1, mbar = gecerli, adc_read() = 0", mct_test_006},
    {"007", "HATA", "sensor_read_mbar", "channel = 4, mbar = gecerli, adc_read() = 1", mct_test_007},
    {NULL, NULL, NULL, NULL, NULL}
};

int main(int argc, char **argv)
{
    const mct_case_t *t;
    int run = 0;
    int bad = 0;
    int skipped = 0;

    mct_save();
    printf("src/sensor.c\n");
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
