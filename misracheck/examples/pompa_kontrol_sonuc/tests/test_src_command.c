/*
 * Birim testleri: src/command.c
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
#include "../../pompa_kontrol/src/command.c"
#undef main
#include "mct.h"

#ifdef MCT_RUN_UNDEFINED
#define MCT_UNDEFINED(f) (f)
#else
#define MCT_UNDEFINED(f) NULL
#endif

MCT_SIZE(ptr, void *, 8U);
MCT_SIZE(0, int32_t, 4U);


static void mct_save(void)
{
    mct_use();
}

static void mct_reset(void)
{
}

/* --------------------------------------------------------------------------
 * command_value (src/command.c:9)
 */

/* 001 [GECERLI] text = geçerli, text[] = "S09"
 */
static void mct_test_001(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    (void)memcpy(mct_text, "S09", 4U);
    mct_ret = command_value(mct_text);
    MCT_INT(mct_ret, 9);
}

/* 002 [HATA] text = geçerli, text[] = "SSS"
 */
static void mct_test_002(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    (void)memcpy(mct_text, "SSS", 4U);
    mct_ret = command_value(mct_text);
    MCT_INT(mct_ret, -1);
}

/* 003 [HATA] text = geçerli, text[] = "a"
 */
static void mct_test_003(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    (void)memcpy(mct_text, "a", 2U);
    mct_ret = command_value(mct_text);
    MCT_INT(mct_ret, -1);
}

/* 004 [GECERLI] text = geçerli, text[] = "S"
 */
static void mct_test_004(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    (void)memcpy(mct_text, "S", 2U);
    mct_ret = command_value(mct_text);
    MCT_INT(mct_ret, 0);
}

/* 005 [HATA] text = NULL
 */
static void mct_test_005(void)
{
    int32_t mct_ret;

    mct_ret = command_value(NULL);
    MCT_INT(mct_ret, -1);
}

/* 006 [HATA] text = geçerli, text[] = ""
 */
static void mct_test_006(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    mct_ret = command_value(mct_text);
    MCT_INT(mct_ret, -1);
}

/* --------------------------------------------------------------------------
 * command_kind (src/command.c:31)
 */

/* 007 [GECERLI] text = geçerli, text[] = "a"
 */
static void mct_test_007(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    (void)memcpy(mct_text, "a", 2U);
    mct_ret = command_kind(mct_text);
    MCT_INT(mct_ret, 0);
}

/* 008 [GECERLI] text = geçerli, text[] = "SRX"
 */
static void mct_test_008(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    (void)memcpy(mct_text, "SRX", 4U);
    mct_ret = command_kind(mct_text);
    MCT_INT(mct_ret, 1);
}

/* 009 [SESSIZ] text = NULL
 */
static void mct_test_009(void)
{
    int32_t mct_ret;

    mct_ret = command_kind(NULL);
    MCT_INT(mct_ret, 0);
}

/* 010 [GECERLI] text = geçerli, text[] = "R12"
 */
static void mct_test_010(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    (void)memcpy(mct_text, "R12", 4U);
    mct_ret = command_kind(mct_text);
    MCT_INT(mct_ret, 3);
}

/* 011 [GECERLI] text = geçerli, text[] = "X12"
 */
static void mct_test_011(void)
{
    static char mct_text[8];
    int32_t mct_ret;

    (void)memcpy(mct_text, "X12", 4U);
    mct_ret = command_kind(mct_text);
    MCT_INT(mct_ret, 3);
}

/* --------------------------------------------------------------------------
 * command_copy (src/command.c:53)
 */

/* 012 [GECERLI] dst = geçerli, dst[] = "a", text = geçerli, text[] = "a"
 */
static void mct_test_012(void)
{
    static char mct_dst[8];
    static char mct_text[8];

    (void)memcpy(mct_dst, "a", 2U);
    (void)memcpy(mct_text, "a", 2U);
    command_copy(mct_dst, mct_text);
    MCT_INT(mct_dst[0], 'a');
    MCT_INT(mct_dst[1], 0);
}

#ifdef MCT_RUN_UNDEFINED
/* U001 [TANIMSIZ] dst = NULL, text = geçerli, text[] = "a"
 * kütüphane fonksiyonuna NULL verildi (src/command.c:55)
 */
static void mct_test_U001(void)
{
    static char mct_text[8];

    (void)memcpy(mct_text, "a", 2U);
    command_copy(NULL, mct_text);
}

#endif

/* --------------------------------------------------------------------------
 * command_percent (src/command.c:59)
 */

/* 013 [GECERLI] used = 1, total = 2147483647
 */
static void mct_test_013(void)
{
    int32_t mct_ret;

    mct_ret = command_percent(1, 2147483647);
    MCT_INT(mct_ret, 0);
}

/* 014 [GECERLI] used = 1, total = -2147483648
 */
static void mct_test_014(void)
{
    int32_t mct_ret;

    mct_ret = command_percent(1, (-2147483647 - 1));
    MCT_INT(mct_ret, 0);
}

#ifdef MCT_RUN_UNDEFINED
/* U002 [TANIMSIZ] used = 1, total = 0
 * sıfıra bölme (src/command.c:61)
 */
static void mct_test_U002(void)
{
    (void)command_percent(1, 0);
}

/* U003 [TANIMSIZ] used = 2147483647, total = 1
 * işaretli tamsayı taşması ('*') (src/command.c:61)
 */
static void mct_test_U003(void)
{
    (void)command_percent(2147483647, 1);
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
    {"001", "GECERLI", "command_value", "text = gecerli, text[] = \"S09\"", mct_test_001},
    {"002", "HATA", "command_value", "text = gecerli, text[] = \"SSS\"", mct_test_002},
    {"003", "HATA", "command_value", "text = gecerli, text[] = \"a\"", mct_test_003},
    {"004", "GECERLI", "command_value", "text = gecerli, text[] = \"S\"", mct_test_004},
    {"005", "HATA", "command_value", "text = NULL", mct_test_005},
    {"006", "HATA", "command_value", "text = gecerli, text[] = \"\"", mct_test_006},
    {"007", "GECERLI", "command_kind", "text = gecerli, text[] = \"a\"", mct_test_007},
    {"008", "GECERLI", "command_kind", "text = gecerli, text[] = \"SRX\"", mct_test_008},
    {"009", "SESSIZ", "command_kind", "text = NULL", mct_test_009},
    {"010", "GECERLI", "command_kind", "text = gecerli, text[] = \"R12\"", mct_test_010},
    {"011", "GECERLI", "command_kind", "text = gecerli, text[] = \"X12\"", mct_test_011},
    {"012", "GECERLI", "command_copy", "dst = gecerli, dst[] = \"a\", text = gecerli, text[] = \"a\"", mct_test_012},
    {"013", "GECERLI", "command_percent", "used = 1, total = 2147483647", mct_test_013},
    {"014", "GECERLI", "command_percent", "used = 1, total = -2147483648", mct_test_014},
    {"U001", "TANIMSIZ", "command_copy", "dst = NULL, text = gecerli, text[] = \"a\"", MCT_UNDEFINED(mct_test_U001)},
    {"U002", "TANIMSIZ", "command_percent", "used = 1, total = 0", MCT_UNDEFINED(mct_test_U002)},
    {"U003", "TANIMSIZ", "command_percent", "used = 2147483647, total = 1", MCT_UNDEFINED(mct_test_U003)},
    {NULL, NULL, NULL, NULL, NULL}
};

int main(int argc, char **argv)
{
    const mct_case_t *t;
    int run = 0;
    int bad = 0;
    int skipped = 0;

    mct_save();
    printf("src/command.c\n");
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
