/*
 * Birim testleri: src/legacy.c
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
#include "../../pompa_kontrol/src/legacy.c"
#undef main
#include "mct.h"

#ifdef MCT_RUN_UNDEFINED
#define MCT_UNDEFINED(f) (f)
#else
#define MCT_UNDEFINED(f) NULL
#endif

MCT_SIZE(ptr, void *, 8U);
MCT_SIZE(0, int32_t, 4U);
MCT_SIZE(1, uint16_t, 2U);
MCT_SIZE(2, uint8_t, 1U);

static unsigned char mct_first_legacy_errors[4U];

static void mct_save(void)
{
    mct_use();
    (void)memcpy(mct_first_legacy_errors, (const void *)&legacy_errors, sizeof(legacy_errors));
}

static void mct_reset(void)
{
    (void)memcpy((void *)&legacy_errors, mct_first_legacy_errors, sizeof(legacy_errors));
}

/* --------------------------------------------------------------------------
 * legacy_checksum (src/legacy.c:9)
 */

/* 001 [GECERLI] data = geçerli, length = 1
 */
static void mct_test_001(void)
{
    static uint8_t mct_data[8];
    uint16_t mct_ret;

    {
        static const uint8_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_data, mct_init, sizeof(mct_init));
    }
    mct_ret = legacy_checksum(mct_data, 1U);
    MCT_UINT(mct_ret, 0U);
    MCT_UINT(legacy_errors, 0U);
}

/* 002 [SESSIZ] data = NULL, length = 0
 */
static void mct_test_002(void)
{
    uint16_t mct_ret;

    mct_ret = legacy_checksum(NULL, 0U);
    MCT_UINT(mct_ret, 0U);
    MCT_UINT(legacy_errors, 0U);
}

/* 003 [GECERLI] data = geçerli, length = 2
 */
static void mct_test_003(void)
{
    static uint8_t mct_data[8];
    uint16_t mct_ret;

    {
        static const uint8_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_data, mct_init, sizeof(mct_init));
    }
    mct_ret = legacy_checksum(mct_data, 2U);
    MCT_UINT(mct_ret, 0U);
    MCT_UINT(legacy_errors, 0U);
}

#ifdef MCT_RUN_UNDEFINED
/* U001 [TANIMSIZ] data = geçerli, length = 65535
 * 'data' sınırlarının dışına erişim; testte 8 eleman var (src/legacy.c:16)
 */
static void mct_test_U001(void)
{
    static uint8_t mct_data[8];

    {
        static const uint8_t mct_init[8] = {1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U};
        (void)memcpy(mct_data, mct_init, sizeof(mct_init));
    }
    (void)legacy_checksum(mct_data, 65535U);
}

/* U002 [TANIMSIZ] data = NULL, length = 1
 * NULL gösterici indisleniyor (src/legacy.c:16)
 */
static void mct_test_U002(void)
{
    (void)legacy_checksum(NULL, 1U);
}

#endif

/* --------------------------------------------------------------------------
 * legacy_scale (src/legacy.c:26)
 */

/* 004 [GECERLI] value = 1, shift = 0
 */
static void mct_test_004(void)
{
    int32_t mct_ret;

    mct_ret = legacy_scale(1, 0U);
    MCT_INT(mct_ret, 1);
}

/* 005 [GECERLI] value = 0, shift = 3
 */
static void mct_test_005(void)
{
    int32_t mct_ret;

    mct_ret = legacy_scale(0, 3U);
    MCT_INT(mct_ret, 0);
}

/* 006 [GECERLI] value = 1, shift = 4
 */
static void mct_test_006(void)
{
    int32_t mct_ret;

    mct_ret = legacy_scale(1, 4U);
    MCT_INT(mct_ret, 16);
}

/* 007 [GECERLI] value = 2147483647, shift = 0
 */
static void mct_test_007(void)
{
    int32_t mct_ret;

    mct_ret = legacy_scale(2147483647, 0U);
    MCT_INT(mct_ret, 2147483647);
}

#ifdef MCT_RUN_UNDEFINED
/* U003 [TANIMSIZ] value = 2147483647, shift = 1
 * işaretli tamsayı taşması ('<<') (src/legacy.c:29)
 */
static void mct_test_U003(void)
{
    (void)legacy_scale(2147483647, 1U);
}

/* U004 [TANIMSIZ] value = -2147483648, shift = 1
 * negatif değer sola kaydırılıyor (src/legacy.c:29)
 */
static void mct_test_U004(void)
{
    (void)legacy_scale((-2147483647 - 1), 1U);
}

#endif

/* --------------------------------------------------------------------------
 * legacy_mode (src/legacy.c:32)
 */

/* 008 [GECERLI] flags = 0
 */
static void mct_test_008(void)
{
    uint8_t mct_ret;

    mct_ret = legacy_mode(0U);
    MCT_UINT(mct_ret, 2U);
}

/* 009 [GECERLI] flags = 255
 */
static void mct_test_009(void)
{
    uint8_t mct_ret;

    mct_ret = legacy_mode(255U);
    MCT_UINT(mct_ret, 8U);
}

/* --------------------------------------------------------------------------
 * legacy_limit (src/legacy.c:45)
 */

/* 010 [GECERLI] value = 1
 */
static void mct_test_010(void)
{
    int32_t mct_ret;

    mct_ret = legacy_limit(1);
    MCT_INT(mct_ret, 1);
}

/* 011 [GECERLI] value = 2147483647
 */
static void mct_test_011(void)
{
    int32_t mct_ret;

    mct_ret = legacy_limit(2147483647);
    MCT_INT(mct_ret, 2147483647);
}

#ifdef MCT_RUN_UNDEFINED
/* U005 [TANIMSIZ] value = 0
 * ilk değer verilmemiş nesne okunuyor ('result') (src/legacy.c:57)
 */
static void mct_test_U005(void)
{
    (void)legacy_limit(0);
}

#endif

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
    {"001", "GECERLI", "legacy_checksum", "data = gecerli, length = 1", mct_test_001},
    {"002", "SESSIZ", "legacy_checksum", "data = NULL, length = 0", mct_test_002},
    {"003", "GECERLI", "legacy_checksum", "data = gecerli, length = 2", mct_test_003},
    {"004", "GECERLI", "legacy_scale", "value = 1, shift = 0", mct_test_004},
    {"005", "GECERLI", "legacy_scale", "value = 0, shift = 3", mct_test_005},
    {"006", "GECERLI", "legacy_scale", "value = 1, shift = 4", mct_test_006},
    {"007", "GECERLI", "legacy_scale", "value = 2147483647, shift = 0", mct_test_007},
    {"008", "GECERLI", "legacy_mode", "flags = 0", mct_test_008},
    {"009", "GECERLI", "legacy_mode", "flags = 255", mct_test_009},
    {"010", "GECERLI", "legacy_limit", "value = 1", mct_test_010},
    {"011", "GECERLI", "legacy_limit", "value = 2147483647", mct_test_011},
    {"U001", "TANIMSIZ", "legacy_checksum", "data = gecerli, length = 65535", MCT_UNDEFINED(mct_test_U001)},
    {"U002", "TANIMSIZ", "legacy_checksum", "data = NULL, length = 1", MCT_UNDEFINED(mct_test_U002)},
    {"U003", "TANIMSIZ", "legacy_scale", "value = 2147483647, shift = 1", MCT_UNDEFINED(mct_test_U003)},
    {"U004", "TANIMSIZ", "legacy_scale", "value = -2147483648, shift = 1", MCT_UNDEFINED(mct_test_U004)},
    {"U005", "TANIMSIZ", "legacy_limit", "value = 0", MCT_UNDEFINED(mct_test_U005)},
    {NULL, NULL, NULL, NULL, NULL}
};

int main(int argc, char **argv)
{
    const mct_case_t *t;
    int run = 0;
    int bad = 0;
    int skipped = 0;

    mct_save();
    printf("src/legacy.c\n");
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
