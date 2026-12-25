/*
 * Birim testleri: src/main.c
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
#include "../../pompa_kontrol/src/main.c"
#undef main
#include "mct.h"

#ifdef MCT_RUN_UNDEFINED
#define MCT_UNDEFINED(f) (f)
#else
#define MCT_UNDEFINED(f) NULL
#endif

MCT_SIZE(ptr, void *, 8U);
MCT_SIZE(0, pump_state_t, 4U);
MCT_SIZE(1, ring_buffer_t, 18U);

/* başka dosyalarda tanımlı değişkenler */
uint32_t legacy_errors;

/* vekil (stub) fonksiyonlar: başka dosyalardaki fonksiyonların yerine geçer */
static int mct_calls_command_value;
static int32_t mct_ret_command_value;
int32_t command_value(const char *a0)
{
    mct_calls_command_value++;
    (void)a0;
    return mct_ret_command_value;
}

static int mct_calls_command_percent;
static int32_t mct_arg_command_percent_0;
static int32_t mct_arg_command_percent_1;
static int32_t mct_ret_command_percent;
int32_t command_percent(int32_t a0, int32_t a1)
{
    mct_calls_command_percent++;
    mct_arg_command_percent_0 = a0;
    mct_arg_command_percent_1 = a1;
    return mct_ret_command_percent;
}

static int mct_calls_legacy_checksum;
static uint16_t mct_arg_legacy_checksum_1;
static uint16_t mct_ret_legacy_checksum;
uint16_t legacy_checksum(const uint8_t *a0, uint16_t a1)
{
    mct_calls_legacy_checksum++;
    (void)a0;
    mct_arg_legacy_checksum_1 = a1;
    return mct_ret_legacy_checksum;
}

static int mct_calls_legacy_scale;
static int32_t mct_arg_legacy_scale_0;
static uint8_t mct_arg_legacy_scale_1;
static int32_t mct_ret_legacy_scale;
int32_t legacy_scale(int32_t a0, uint8_t a1)
{
    mct_calls_legacy_scale++;
    mct_arg_legacy_scale_0 = a0;
    mct_arg_legacy_scale_1 = a1;
    return mct_ret_legacy_scale;
}

static int mct_calls_legacy_limit;
static int32_t mct_arg_legacy_limit_0;
static int32_t mct_ret_legacy_limit;
int32_t legacy_limit(int32_t a0)
{
    mct_calls_legacy_limit++;
    mct_arg_legacy_limit_0 = a0;
    return mct_ret_legacy_limit;
}

static int mct_calls_legacy_mode;
static uint8_t mct_arg_legacy_mode_0;
static uint8_t mct_ret_legacy_mode;
uint8_t legacy_mode(uint8_t a0)
{
    mct_calls_legacy_mode++;
    mct_arg_legacy_mode_0 = a0;
    return mct_ret_legacy_mode;
}

static int mct_calls_command_copy;
static char mct_out_command_copy_0;
void command_copy(char *a0, const char *a1)
{
    mct_calls_command_copy++;
    (void)a0;
    (void)a1;
    if (a0 != NULL)
    {
        *a0 = mct_out_command_copy_0;
    }
}

static int mct_calls_command_kind;
static int32_t mct_ret_command_kind;
int32_t command_kind(const char *a0)
{
    mct_calls_command_kind++;
    (void)a0;
    return mct_ret_command_kind;
}

static int mct_calls_sensor_read_mbar;
static uint8_t mct_arg_sensor_read_mbar_0;
static uint32_t mct_out_sensor_read_mbar_1;
static pk_status_t mct_ret_sensor_read_mbar;
pk_status_t sensor_read_mbar(uint8_t a0, uint32_t *a1)
{
    mct_calls_sensor_read_mbar++;
    mct_arg_sensor_read_mbar_0 = a0;
    (void)a1;
    if (a1 != NULL)
    {
        *a1 = mct_out_sensor_read_mbar_1;
    }
    return mct_ret_sensor_read_mbar;
}

static int mct_calls_pump_step;
static uint32_t mct_arg_pump_step_1;
static pump_state_t mct_out_pump_step_0;
static pk_status_t mct_ret_pump_step;
pk_status_t pump_step(pump_state_t *a0, uint32_t a1)
{
    mct_calls_pump_step++;
    (void)a0;
    mct_arg_pump_step_1 = a1;
    if (a0 != NULL)
    {
        *a0 = mct_out_pump_step_0;
    }
    return mct_ret_pump_step;
}

static int mct_calls_rb_push;
static int16_t mct_arg_rb_push_1;
static pk_status_t mct_ret_rb_push;
pk_status_t rb_push(ring_buffer_t *a0, int16_t a1)
{
    mct_calls_rb_push++;
    (void)a0;
    mct_arg_rb_push_1 = a1;
    return mct_ret_rb_push;
}

static int mct_calls_pump_duty;
static uint32_t mct_arg_pump_duty_0;
static uint8_t mct_ret_pump_duty;
uint8_t pump_duty(uint32_t a0)
{
    mct_calls_pump_duty++;
    mct_arg_pump_duty_0 = a0;
    return mct_ret_pump_duty;
}

static int mct_calls_rb_init;
static pk_status_t mct_ret_rb_init;
pk_status_t rb_init(ring_buffer_t *a0)
{
    mct_calls_rb_init++;
    (void)a0;
    return mct_ret_rb_init;
}

static int mct_calls_rb_average;
static pk_status_t mct_ret_rb_average;
pk_status_t rb_average(const ring_buffer_t *a0, int16_t *a1)
{
    mct_calls_rb_average++;
    (void)a0;
    (void)a1;
    return mct_ret_rb_average;
}

static unsigned char mct_first_legacy_errors[4U];

static void mct_save(void)
{
    mct_use();
    (void)memcpy(mct_first_legacy_errors, (const void *)&legacy_errors, sizeof(legacy_errors));
}

static void mct_reset(void)
{
    (void)memcpy((void *)&legacy_errors, mct_first_legacy_errors, sizeof(legacy_errors));
    mct_calls_command_value = 0;
    (void)memset(&mct_ret_command_value, 0, sizeof(mct_ret_command_value));
    mct_calls_command_percent = 0;
    (void)memset(&mct_ret_command_percent, 0, sizeof(mct_ret_command_percent));
    mct_calls_legacy_checksum = 0;
    (void)memset(&mct_ret_legacy_checksum, 0, sizeof(mct_ret_legacy_checksum));
    mct_calls_legacy_scale = 0;
    (void)memset(&mct_ret_legacy_scale, 0, sizeof(mct_ret_legacy_scale));
    mct_calls_legacy_limit = 0;
    (void)memset(&mct_ret_legacy_limit, 0, sizeof(mct_ret_legacy_limit));
    mct_calls_legacy_mode = 0;
    (void)memset(&mct_ret_legacy_mode, 0, sizeof(mct_ret_legacy_mode));
    mct_calls_command_copy = 0;
    (void)memset(&mct_out_command_copy_0, 0, sizeof(mct_out_command_copy_0));
    mct_calls_command_kind = 0;
    (void)memset(&mct_ret_command_kind, 0, sizeof(mct_ret_command_kind));
    mct_calls_sensor_read_mbar = 0;
    (void)memset(&mct_out_sensor_read_mbar_1, 0, sizeof(mct_out_sensor_read_mbar_1));
    (void)memset(&mct_ret_sensor_read_mbar, 0, sizeof(mct_ret_sensor_read_mbar));
    mct_calls_pump_step = 0;
    (void)memset(&mct_out_pump_step_0, 0, sizeof(mct_out_pump_step_0));
    (void)memset(&mct_ret_pump_step, 0, sizeof(mct_ret_pump_step));
    mct_calls_rb_push = 0;
    (void)memset(&mct_ret_rb_push, 0, sizeof(mct_ret_rb_push));
    mct_calls_pump_duty = 0;
    (void)memset(&mct_ret_pump_duty, 0, sizeof(mct_ret_pump_duty));
    mct_calls_rb_init = 0;
    (void)memset(&mct_ret_rb_init, 0, sizeof(mct_ret_rb_init));
    mct_calls_rb_average = 0;
    (void)memset(&mct_ret_rb_average, 0, sizeof(mct_ret_rb_average));
}

/* --------------------------------------------------------------------------
 * commands_ok (src/main.c:13)
 */

/* 001 [GECERLI] command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1
 */
static void mct_test_001(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 50;
    mct_ret_legacy_checksum = 0U;
    mct_ret_legacy_scale = 4;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 002 [GECERLI] command_value() = 1, command_percent() = 1, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1
 */
static void mct_test_002(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 1;
    mct_ret_legacy_checksum = 1U;
    mct_ret_legacy_scale = 1;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 003 [GECERLI] command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 1, legacy_mode() = 8, command_kind() = 1
 */
static void mct_test_003(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 50;
    mct_ret_legacy_checksum = 0U;
    mct_ret_legacy_scale = 4;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 8U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 1);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 004 [GECERLI] command_value() = 1, command_percent() = 1, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 0
 */
static void mct_test_004(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 1;
    mct_ret_legacy_checksum = 1U;
    mct_ret_legacy_scale = 1;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 0;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 005 [GECERLI] command_value() = 1, command_percent() = 50, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1
 */
static void mct_test_005(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 50;
    mct_ret_legacy_checksum = 1U;
    mct_ret_legacy_scale = 1;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 006 [GECERLI] command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1
 */
static void mct_test_006(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 50;
    mct_ret_legacy_checksum = 0U;
    mct_ret_legacy_scale = 1;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 007 [GECERLI] command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 0, legacy_mode() = 1, command_kind() = 1
 */
static void mct_test_007(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 50;
    mct_ret_legacy_checksum = 0U;
    mct_ret_legacy_scale = 4;
    mct_ret_legacy_limit = 0;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 008 [GECERLI] command_value() = 1, command_percent() = 1, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 2147483647
 */
static void mct_test_008(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 1;
    mct_ret_legacy_checksum = 1U;
    mct_ret_legacy_scale = 1;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 2147483647;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 009 [GECERLI] command_value() = 1, command_percent() = 2147483647, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1
 */
static void mct_test_009(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 2147483647;
    mct_ret_legacy_checksum = 1U;
    mct_ret_legacy_scale = 1;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 010 [GECERLI] command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 2147483647, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1
 */
static void mct_test_010(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 50;
    mct_ret_legacy_checksum = 0U;
    mct_ret_legacy_scale = 2147483647;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 011 [GECERLI] command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 1, legacy_mode() = 255, command_kind() = 1
 */
static void mct_test_011(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 50;
    mct_ret_legacy_checksum = 0U;
    mct_ret_legacy_scale = 4;
    mct_ret_legacy_limit = 1;
    mct_ret_legacy_mode = 255U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* 012 [GECERLI] command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 2147483647, legacy_mode() = 1, command_kind() = 1
 */
static void mct_test_012(void)
{
    _Bool mct_ret;

    mct_ret_command_value = 1;
    mct_ret_command_percent = 50;
    mct_ret_legacy_checksum = 0U;
    mct_ret_legacy_scale = 4;
    mct_ret_legacy_limit = 2147483647;
    mct_ret_legacy_mode = 1U;
    mct_out_command_copy_0 = 1;
    mct_ret_command_kind = 1;
    mct_ret = commands_ok();
    MCT_INT(mct_ret, 0);
    MCT_UINT(legacy_errors, 0U);
    MCT_INT(mct_calls_command_value, 1);
    MCT_INT(mct_calls_command_percent, 1);
    MCT_INT(mct_arg_command_percent_0, 1);
    MCT_INT(mct_arg_command_percent_1, 240);
    MCT_INT(mct_calls_legacy_checksum, 1);
    MCT_UINT(mct_arg_legacy_checksum_1, 3U);
    MCT_INT(mct_calls_legacy_scale, 1);
    MCT_INT(mct_arg_legacy_scale_0, 1);
    MCT_UINT(mct_arg_legacy_scale_1, 2U);
    MCT_INT(mct_calls_legacy_limit, 1);
    MCT_INT(mct_arg_legacy_limit_0, 1);
    MCT_INT(mct_calls_legacy_mode, 1);
    MCT_UINT(mct_arg_legacy_mode_0, 1U);
    MCT_INT(mct_calls_command_copy, 1);
    MCT_INT(mct_calls_command_kind, 1);
}

/* --------------------------------------------------------------------------
 * control_step (src/main.c:32)
 */

/* 013 [SESSIZ] history = NULL, state = geçerli, state[0] = (pump_state_t)4, sensor_read_mbar() = PK_OK, pump_step() = PK_OK, rb_push() = PK_OK, pump_duty() = 1
 */
static void mct_test_013(void)
{
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_state[0] = (pump_state_t)4;
    mct_ret_sensor_read_mbar = PK_OK;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_OK;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_OK;
    mct_ret_pump_duty = 1U;
    mct_ret = control_step(NULL, mct_state);
    MCT_INT(mct_ret, 1);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_state[2], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 1);
    MCT_UINT(mct_arg_pump_step_1, 1U);
    MCT_INT(mct_calls_rb_push, 1);
    MCT_INT(mct_arg_rb_push_1, 1);
    MCT_INT(mct_calls_pump_duty, 1);
    MCT_UINT(mct_arg_pump_duty_0, 1U);
}

/* 014 [HATA] history = geçerli, state = geçerli, sensor_read_mbar() = PK_OK, pump_step() = PK_OK, rb_push() = PK_ERR_NULL, pump_duty() = 1
 */
static void mct_test_014(void)
{
    static ring_buffer_t mct_history;
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_OK;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_OK;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_ERR_NULL;
    mct_ret_pump_duty = 1U;
    mct_ret = control_step(&mct_history, mct_state);
    MCT_INT(mct_ret, 0);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 1);
    MCT_UINT(mct_arg_pump_step_1, 1U);
    MCT_INT(mct_calls_rb_push, 1);
    MCT_INT(mct_arg_rb_push_1, 1);
    MCT_INT(mct_calls_pump_duty, 0);
}

/* 015 [HATA] history = geçerli, state = geçerli, sensor_read_mbar() = PK_ERR_NULL, pump_step() = PK_OK, rb_push() = PK_OK, pump_duty() = 1
 */
static void mct_test_015(void)
{
    static ring_buffer_t mct_history;
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_ERR_NULL;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_OK;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_OK;
    mct_ret_pump_duty = 1U;
    mct_ret = control_step(&mct_history, mct_state);
    MCT_INT(mct_ret, 0);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 0);
    MCT_INT(mct_calls_rb_push, 0);
    MCT_INT(mct_calls_pump_duty, 0);
}

/* 016 [HATA] history = geçerli, state = NULL, sensor_read_mbar() = PK_ERR_RANGE, pump_step() = PK_ERR_SENSOR, rb_push() = PK_ERR_SENSOR, pump_duty() = 1
 */
static void mct_test_016(void)
{
    static ring_buffer_t mct_history;
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_ERR_RANGE;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_ERR_SENSOR;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_ERR_SENSOR;
    mct_ret_pump_duty = 1U;
    mct_ret = control_step(&mct_history, NULL);
    MCT_INT(mct_ret, 0);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 0);
    MCT_INT(mct_calls_rb_push, 0);
    MCT_INT(mct_calls_pump_duty, 0);
}

/* 017 [HATA] history = geçerli, state = geçerli, sensor_read_mbar() = PK_ERR_FULL, pump_step() = PK_ERR_RANGE, rb_push() = PK_ERR_RANGE, pump_duty() = 1
 */
static void mct_test_017(void)
{
    static ring_buffer_t mct_history;
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_ERR_FULL;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_ERR_RANGE;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_ERR_RANGE;
    mct_ret_pump_duty = 1U;
    mct_ret = control_step(&mct_history, mct_state);
    MCT_INT(mct_ret, 0);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 0);
    MCT_INT(mct_calls_rb_push, 0);
    MCT_INT(mct_calls_pump_duty, 0);
}

/* 018 [HATA] history = geçerli, state = geçerli, sensor_read_mbar() = PK_ERR_EMPTY, pump_step() = PK_ERR_NULL, rb_push() = PK_ERR_FULL, pump_duty() = 1
 */
static void mct_test_018(void)
{
    static ring_buffer_t mct_history;
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_ERR_EMPTY;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_ERR_NULL;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_ERR_FULL;
    mct_ret_pump_duty = 1U;
    mct_ret = control_step(&mct_history, mct_state);
    MCT_INT(mct_ret, 0);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 0);
    MCT_INT(mct_calls_rb_push, 0);
    MCT_INT(mct_calls_pump_duty, 0);
}

/* 019 [HATA] history = geçerli, state = geçerli, sensor_read_mbar() = PK_OK, pump_step() = PK_OK, rb_push() = PK_OK, pump_duty() = 101
 */
static void mct_test_019(void)
{
    static ring_buffer_t mct_history;
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_OK;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_OK;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_OK;
    mct_ret_pump_duty = 101U;
    mct_ret = control_step(&mct_history, mct_state);
    MCT_INT(mct_ret, 0);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 1);
    MCT_UINT(mct_arg_pump_step_1, 1U);
    MCT_INT(mct_calls_rb_push, 1);
    MCT_INT(mct_arg_rb_push_1, 1);
    MCT_INT(mct_calls_pump_duty, 1);
    MCT_UINT(mct_arg_pump_duty_0, 1U);
}

/* 020 [HATA] history = geçerli, state = geçerli, sensor_read_mbar() = PK_OK, pump_step() = PK_ERR_FULL, rb_push() = PK_ERR_EMPTY, pump_duty() = 1
 */
static void mct_test_020(void)
{
    static ring_buffer_t mct_history;
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_OK;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_ERR_FULL;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_ERR_EMPTY;
    mct_ret_pump_duty = 1U;
    mct_ret = control_step(&mct_history, mct_state);
    MCT_INT(mct_ret, 0);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 1);
    MCT_UINT(mct_arg_pump_step_1, 1U);
    MCT_INT(mct_calls_rb_push, 0);
    MCT_INT(mct_calls_pump_duty, 0);
}

/* 021 [HATA] history = geçerli, state = geçerli, sensor_read_mbar() = PK_ERR_SENSOR, pump_step() = PK_ERR_EMPTY, rb_push() = PK_OK, pump_duty() = 1
 */
static void mct_test_021(void)
{
    static ring_buffer_t mct_history;
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_ERR_SENSOR;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_ERR_EMPTY;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_OK;
    mct_ret_pump_duty = 1U;
    mct_ret = control_step(&mct_history, mct_state);
    MCT_INT(mct_ret, 0);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 0);
    MCT_INT(mct_calls_rb_push, 0);
    MCT_INT(mct_calls_pump_duty, 0);
}

/* 022 [GECERLI] history = geçerli, state = geçerli, sensor_read_mbar() = PK_OK, pump_step() = PK_OK, rb_push() = PK_OK, pump_duty() = 100
 */
static void mct_test_022(void)
{
    static ring_buffer_t mct_history;
    static pump_state_t mct_state[8];
    _Bool mct_ret;

    mct_ret_sensor_read_mbar = PK_OK;
    mct_out_sensor_read_mbar_1 = 1U;
    mct_ret_pump_step = PK_OK;
    mct_out_pump_step_0 = PUMP_STOPPED;
    mct_ret_rb_push = PK_OK;
    mct_ret_pump_duty = 100U;
    mct_ret = control_step(&mct_history, mct_state);
    MCT_INT(mct_ret, 1);
    MCT_INT(mct_history.data[0], 0);
    MCT_INT(mct_history.data[1], 0);
    MCT_INT(mct_history.data[2], 0);
    MCT_INT(mct_history.data[3], 0);
    MCT_INT(mct_history.data[4], 0);
    MCT_INT(mct_history.data[5], 0);
    MCT_INT(mct_history.data[6], 0);
    MCT_INT(mct_history.data[7], 0);
    MCT_UINT(mct_history.head, 0U);
    MCT_UINT(mct_history.count, 0U);
    MCT_INT(mct_state[0], PUMP_STOPPED);
    MCT_INT(mct_state[1], PUMP_STOPPED);
    MCT_INT(mct_calls_sensor_read_mbar, 1);
    MCT_UINT(mct_arg_sensor_read_mbar_0, 0U);
    MCT_INT(mct_calls_pump_step, 1);
    MCT_UINT(mct_arg_pump_step_1, 1U);
    MCT_INT(mct_calls_rb_push, 1);
    MCT_INT(mct_arg_rb_push_1, 1);
    MCT_INT(mct_calls_pump_duty, 1);
    MCT_UINT(mct_arg_pump_duty_0, 1U);
}

/* --------------------------------------------------------------------------
 * main (src/main.c:48)
 */

/* test üretilmedi: main programın giriş noktasıdır, birim testi yapılmaz */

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
    {"001", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1", mct_test_001},
    {"002", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 1, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1", mct_test_002},
    {"003", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 1, legacy_mode() = 8, command_kind() = 1", mct_test_003},
    {"004", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 1, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 0", mct_test_004},
    {"005", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 50, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1", mct_test_005},
    {"006", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1", mct_test_006},
    {"007", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 0, legacy_mode() = 1, command_kind() = 1", mct_test_007},
    {"008", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 1, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 2147483647", mct_test_008},
    {"009", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 2147483647, legacy_checksum() = 1, legacy_scale() = 1, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1", mct_test_009},
    {"010", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 2147483647, legacy_limit() = 1, legacy_mode() = 1, command_kind() = 1", mct_test_010},
    {"011", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 1, legacy_mode() = 255, command_kind() = 1", mct_test_011},
    {"012", "GECERLI", "commands_ok", "command_value() = 1, command_percent() = 50, legacy_checksum() = 0, legacy_scale() = 4, legacy_limit() = 2147483647, legacy_mode() = 1, command_kind() = 1", mct_test_012},
    {"013", "SESSIZ", "control_step", "history = NULL, state = gecerli, state[0] = (pump_state_t)4, sensor_read_mbar() = PK_OK, pump_step() = PK_OK, rb_push() = PK_OK, pump_duty() = 1", mct_test_013},
    {"014", "HATA", "control_step", "history = gecerli, state = gecerli, sensor_read_mbar() = PK_OK, pump_step() = PK_OK, rb_push() = PK_ERR_NULL, pump_duty() = 1", mct_test_014},
    {"015", "HATA", "control_step", "history = gecerli, state = gecerli, sensor_read_mbar() = PK_ERR_NULL, pump_step() = PK_OK, rb_push() = PK_OK, pump_duty() = 1", mct_test_015},
    {"016", "HATA", "control_step", "history = gecerli, state = NULL, sensor_read_mbar() = PK_ERR_RANGE, pump_step() = PK_ERR_SENSOR, rb_push() = PK_ERR_SENSOR, pump_duty() = 1", mct_test_016},
    {"017", "HATA", "control_step", "history = gecerli, state = gecerli, sensor_read_mbar() = PK_ERR_FULL, pump_step() = PK_ERR_RANGE, rb_push() = PK_ERR_RANGE, pump_duty() = 1", mct_test_017},
    {"018", "HATA", "control_step", "history = gecerli, state = gecerli, sensor_read_mbar() = PK_ERR_EMPTY, pump_step() = PK_ERR_NULL, rb_push() = PK_ERR_FULL, pump_duty() = 1", mct_test_018},
    {"019", "HATA", "control_step", "history = gecerli, state = gecerli, sensor_read_mbar() = PK_OK, pump_step() = PK_OK, rb_push() = PK_OK, pump_duty() = 101", mct_test_019},
    {"020", "HATA", "control_step", "history = gecerli, state = gecerli, sensor_read_mbar() = PK_OK, pump_step() = PK_ERR_FULL, rb_push() = PK_ERR_EMPTY, pump_duty() = 1", mct_test_020},
    {"021", "HATA", "control_step", "history = gecerli, state = gecerli, sensor_read_mbar() = PK_ERR_SENSOR, pump_step() = PK_ERR_EMPTY, rb_push() = PK_OK, pump_duty() = 1", mct_test_021},
    {"022", "GECERLI", "control_step", "history = gecerli, state = gecerli, sensor_read_mbar() = PK_OK, pump_step() = PK_OK, rb_push() = PK_OK, pump_duty() = 100", mct_test_022},
    {NULL, NULL, NULL, NULL, NULL}
};

int main(int argc, char **argv)
{
    const mct_case_t *t;
    int run = 0;
    int bad = 0;
    int skipped = 0;

    mct_save();
    printf("src/main.c\n");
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
