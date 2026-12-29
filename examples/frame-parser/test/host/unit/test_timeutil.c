/* Time-wrap tests: a 32-bit ms tick wraps after ~49.7 days of uptime.
 * These bugs never appear in bench testing; they appear in the field. Test them explicitly. */
#include "timeutil.h"
#include "unity.h"

#include <stdint.h>

void setUp(void) {}
void tearDown(void) {}

/* REQ-SYS-001: timeouts behave identically across the tick counter wrap. */
static void test_REQ_SYS_001_elapsed_across_wrap(void)
{
    TEST_ASSERT_EQUAL_UINT32(20U, time_elapsed_ms(9U, UINT32_MAX - 10U));
}

static void test_REQ_SYS_001_timeout_across_wrap(void)
{
    const uint32_t start = UINT32_MAX - 5U;
    TEST_ASSERT_FALSE(time_expired(start + 9U, start, 10U)); /* now has wrapped to 3 */
    TEST_ASSERT_TRUE(time_expired(start + 10U, start, 10U));
}

static void test_REQ_SYS_001_sweep_all_wrap_offsets(void)
{
    for (uint32_t back = 0; back < 1000U; back++) {
        const uint32_t start = (uint32_t)(0U - back);
        TEST_ASSERT_FALSE(time_expired(start + 499U, start, 500U));
        TEST_ASSERT_TRUE(time_expired(start + 500U, start, 500U));
    }
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_REQ_SYS_001_elapsed_across_wrap);
    RUN_TEST(test_REQ_SYS_001_timeout_across_wrap);
    RUN_TEST(test_REQ_SYS_001_sweep_all_wrap_offsets);
    return UNITY_END();
}
