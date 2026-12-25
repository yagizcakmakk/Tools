/*
 * Birim testleri: src/ring_buffer.c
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
#include "../../pompa_kontrol/src/ring_buffer.c"
#undef main
#include "mct.h"

#ifdef MCT_RUN_UNDEFINED
#define MCT_UNDEFINED(f) (f)
#else
#define MCT_UNDEFINED(f) NULL
#endif

MCT_SIZE(ptr, void *, 8U);
MCT_SIZE(0, int16_t, 2U);
MCT_SIZE(1, pk_status_t, 4U);
MCT_SIZE(2, ring_buffer_t, 18U);


static void mct_save(void)
{
    mct_use();
}

static void mct_reset(void)
{
}

/* --------------------------------------------------------------------------
 * rb_init (src/ring_buffer.c:5)
 */

/* 001 [HATA] rb = NULL
 */
static void mct_test_001(void)
{
    pk_status_t mct_ret;

    mct_ret = rb_init(NULL);
    MCT_INT(mct_ret, PK_ERR_NULL);
}

/* 002 [GECERLI] rb = geçerli
 */
static void mct_test_002(void)
{
    static ring_buffer_t mct_rb;
    pk_status_t mct_ret;

    mct_rb.head = 1U;
    mct_rb.count = 1U;
    mct_ret = rb_init(&mct_rb);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_rb.data[0], 0);
    MCT_INT(mct_rb.data[1], 0);
    MCT_INT(mct_rb.data[2], 0);
    MCT_INT(mct_rb.data[3], 0);
    MCT_INT(mct_rb.data[4], 0);
    MCT_INT(mct_rb.data[5], 0);
    MCT_INT(mct_rb.data[6], 0);
    MCT_INT(mct_rb.data[7], 0);
    MCT_UINT(mct_rb.head, 0U);
    MCT_UINT(mct_rb.count, 0U);
}

/* --------------------------------------------------------------------------
 * rb_push (src/ring_buffer.c:22)
 */

/* 003 [GECERLI] rb = geçerli, value = 32767
 */
static void mct_test_003(void)
{
    static ring_buffer_t mct_rb;
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.head = 1U;
    mct_rb.count = 1U;
    mct_ret = rb_push(&mct_rb, 32767);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_rb.data[0], 1);
    MCT_INT(mct_rb.data[1], 32767);
    MCT_INT(mct_rb.data[2], 1);
    MCT_INT(mct_rb.data[3], 1);
    MCT_INT(mct_rb.data[4], 1);
    MCT_INT(mct_rb.data[5], 1);
    MCT_INT(mct_rb.data[6], 1);
    MCT_INT(mct_rb.data[7], 1);
    MCT_UINT(mct_rb.head, 2U);
    MCT_UINT(mct_rb.count, 2U);
}

/* 004 [HATA] rb = geçerli, rb->count = 8, value = -32768
 */
static void mct_test_004(void)
{
    static ring_buffer_t mct_rb;
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.head = 1U;
    mct_rb.count = 8U;
    mct_ret = rb_push(&mct_rb, -32768);
    MCT_INT(mct_ret, PK_ERR_FULL);
    MCT_INT(mct_rb.data[0], 1);
    MCT_INT(mct_rb.data[1], 1);
    MCT_INT(mct_rb.data[2], 1);
    MCT_INT(mct_rb.data[3], 1);
    MCT_INT(mct_rb.data[4], 1);
    MCT_INT(mct_rb.data[5], 1);
    MCT_INT(mct_rb.data[6], 1);
    MCT_INT(mct_rb.data[7], 1);
    MCT_UINT(mct_rb.head, 1U);
    MCT_UINT(mct_rb.count, 8U);
}

/* 005 [HATA] rb = geçerli, rb->head = 8, value = 1
 */
static void mct_test_005(void)
{
    static ring_buffer_t mct_rb;
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.head = 8U;
    mct_rb.count = 1U;
    mct_ret = rb_push(&mct_rb, 1);
    MCT_INT(mct_ret, PK_ERR_RANGE);
    MCT_INT(mct_rb.data[0], 1);
    MCT_INT(mct_rb.data[1], 1);
    MCT_INT(mct_rb.data[2], 1);
    MCT_INT(mct_rb.data[3], 1);
    MCT_INT(mct_rb.data[4], 1);
    MCT_INT(mct_rb.data[5], 1);
    MCT_INT(mct_rb.data[6], 1);
    MCT_INT(mct_rb.data[7], 1);
    MCT_UINT(mct_rb.head, 8U);
    MCT_UINT(mct_rb.count, 1U);
}

/* 006 [HATA] rb = NULL, value = 1
 */
static void mct_test_006(void)
{
    pk_status_t mct_ret;

    mct_ret = rb_push(NULL, 1);
    MCT_INT(mct_ret, PK_ERR_NULL);
}

/* 007 [GECERLI] rb = geçerli, rb->head = 7, value = 1
 */
static void mct_test_007(void)
{
    static ring_buffer_t mct_rb;
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.head = 7U;
    mct_rb.count = 1U;
    mct_ret = rb_push(&mct_rb, 1);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_rb.data[0], 1);
    MCT_INT(mct_rb.data[1], 1);
    MCT_INT(mct_rb.data[2], 1);
    MCT_INT(mct_rb.data[3], 1);
    MCT_INT(mct_rb.data[4], 1);
    MCT_INT(mct_rb.data[5], 1);
    MCT_INT(mct_rb.data[6], 1);
    MCT_INT(mct_rb.data[7], 1);
    MCT_UINT(mct_rb.head, 0U);
    MCT_UINT(mct_rb.count, 2U);
}

/* 008 [HATA] rb = geçerli, rb->count = 9, value = 1
 */
static void mct_test_008(void)
{
    static ring_buffer_t mct_rb;
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.head = 1U;
    mct_rb.count = 9U;
    mct_ret = rb_push(&mct_rb, 1);
    MCT_INT(mct_ret, PK_ERR_FULL);
    MCT_INT(mct_rb.data[0], 1);
    MCT_INT(mct_rb.data[1], 1);
    MCT_INT(mct_rb.data[2], 1);
    MCT_INT(mct_rb.data[3], 1);
    MCT_INT(mct_rb.data[4], 1);
    MCT_INT(mct_rb.data[5], 1);
    MCT_INT(mct_rb.data[6], 1);
    MCT_INT(mct_rb.data[7], 1);
    MCT_UINT(mct_rb.head, 1U);
    MCT_UINT(mct_rb.count, 9U);
}

/* 009 [HATA] rb = geçerli, rb->head = 9, value = 1
 */
static void mct_test_009(void)
{
    static ring_buffer_t mct_rb;
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.head = 9U;
    mct_rb.count = 1U;
    mct_ret = rb_push(&mct_rb, 1);
    MCT_INT(mct_ret, PK_ERR_RANGE);
    MCT_INT(mct_rb.data[0], 1);
    MCT_INT(mct_rb.data[1], 1);
    MCT_INT(mct_rb.data[2], 1);
    MCT_INT(mct_rb.data[3], 1);
    MCT_INT(mct_rb.data[4], 1);
    MCT_INT(mct_rb.data[5], 1);
    MCT_INT(mct_rb.data[6], 1);
    MCT_INT(mct_rb.data[7], 1);
    MCT_UINT(mct_rb.head, 9U);
    MCT_UINT(mct_rb.count, 1U);
}

/* --------------------------------------------------------------------------
 * rb_average (src/ring_buffer.c:51)
 */

/* 010 [GECERLI] rb = geçerli, average = geçerli
 */
static void mct_test_010(void)
{
    static ring_buffer_t mct_rb;
    static int16_t mct_average[8];
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.count = 1U;
    {
        static const int16_t mct_init[8] = {1, 2, 3, 4, 5, 6, 7, 8};
        (void)memcpy(mct_average, mct_init, sizeof(mct_init));
    }
    mct_ret = rb_average(&mct_rb, mct_average);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_average[0], 1);
    MCT_INT(mct_average[1], 2);
}

/* 011 [HATA] rb = geçerli, average = NULL
 */
static void mct_test_011(void)
{
    static ring_buffer_t mct_rb;
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.count = 1U;
    mct_ret = rb_average(&mct_rb, NULL);
    MCT_INT(mct_ret, PK_ERR_NULL);
}

/* 012 [HATA] rb = geçerli, rb->count = 0, average = geçerli
 */
static void mct_test_012(void)
{
    static ring_buffer_t mct_rb;
    static int16_t mct_average[8];
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    {
        static const int16_t mct_init[8] = {1, 2, 3, 4, 5, 6, 7, 8};
        (void)memcpy(mct_average, mct_init, sizeof(mct_init));
    }
    mct_ret = rb_average(&mct_rb, mct_average);
    MCT_INT(mct_ret, PK_ERR_EMPTY);
    MCT_INT(mct_average[0], 1);
    MCT_INT(mct_average[1], 2);
}

/* 013 [HATA] rb = geçerli, rb->count = 9, average = geçerli
 */
static void mct_test_013(void)
{
    static ring_buffer_t mct_rb;
    static int16_t mct_average[8];
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.count = 9U;
    {
        static const int16_t mct_init[8] = {1, 2, 3, 4, 5, 6, 7, 8};
        (void)memcpy(mct_average, mct_init, sizeof(mct_init));
    }
    mct_ret = rb_average(&mct_rb, mct_average);
    MCT_INT(mct_ret, PK_ERR_RANGE);
    MCT_INT(mct_average[0], 1);
    MCT_INT(mct_average[1], 2);
}

/* 014 [GECERLI] rb = geçerli, rb->count = 8, average = geçerli
 */
static void mct_test_014(void)
{
    static ring_buffer_t mct_rb;
    static int16_t mct_average[8];
    pk_status_t mct_ret;

    mct_rb.data[0] = 1;
    mct_rb.data[1] = 1;
    mct_rb.data[2] = 1;
    mct_rb.data[3] = 1;
    mct_rb.data[4] = 1;
    mct_rb.data[5] = 1;
    mct_rb.data[6] = 1;
    mct_rb.data[7] = 1;
    mct_rb.count = 8U;
    {
        static const int16_t mct_init[8] = {1, 2, 3, 4, 5, 6, 7, 8};
        (void)memcpy(mct_average, mct_init, sizeof(mct_init));
    }
    mct_ret = rb_average(&mct_rb, mct_average);
    MCT_INT(mct_ret, PK_OK);
    MCT_INT(mct_average[0], 1);
    MCT_INT(mct_average[1], 2);
}

/* 015 [HATA] rb = NULL, average = geçerli
 */
static void mct_test_015(void)
{
    static int16_t mct_average[8];
    pk_status_t mct_ret;

    {
        static const int16_t mct_init[8] = {1, 2, 3, 4, 5, 6, 7, 8};
        (void)memcpy(mct_average, mct_init, sizeof(mct_init));
    }
    mct_ret = rb_average(NULL, mct_average);
    MCT_INT(mct_ret, PK_ERR_NULL);
    MCT_INT(mct_average[0], 1);
    MCT_INT(mct_average[1], 2);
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
    {"001", "HATA", "rb_init", "rb = NULL", mct_test_001},
    {"002", "GECERLI", "rb_init", "rb = gecerli", mct_test_002},
    {"003", "GECERLI", "rb_push", "rb = gecerli, value = 32767", mct_test_003},
    {"004", "HATA", "rb_push", "rb = gecerli, rb->count = 8, value = -32768", mct_test_004},
    {"005", "HATA", "rb_push", "rb = gecerli, rb->head = 8, value = 1", mct_test_005},
    {"006", "HATA", "rb_push", "rb = NULL, value = 1", mct_test_006},
    {"007", "GECERLI", "rb_push", "rb = gecerli, rb->head = 7, value = 1", mct_test_007},
    {"008", "HATA", "rb_push", "rb = gecerli, rb->count = 9, value = 1", mct_test_008},
    {"009", "HATA", "rb_push", "rb = gecerli, rb->head = 9, value = 1", mct_test_009},
    {"010", "GECERLI", "rb_average", "rb = gecerli, average = gecerli", mct_test_010},
    {"011", "HATA", "rb_average", "rb = gecerli, average = NULL", mct_test_011},
    {"012", "HATA", "rb_average", "rb = gecerli, rb->count = 0, average = gecerli", mct_test_012},
    {"013", "HATA", "rb_average", "rb = gecerli, rb->count = 9, average = gecerli", mct_test_013},
    {"014", "GECERLI", "rb_average", "rb = gecerli, rb->count = 8, average = gecerli", mct_test_014},
    {"015", "HATA", "rb_average", "rb = NULL, average = gecerli", mct_test_015},
    {NULL, NULL, NULL, NULL, NULL}
};

int main(int argc, char **argv)
{
    const mct_case_t *t;
    int run = 0;
    int bad = 0;
    int skipped = 0;

    mct_save();
    printf("src/ring_buffer.c\n");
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
