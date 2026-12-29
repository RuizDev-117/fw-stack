#include "hex.h"
#include "unity.h"

#include <stdio.h>
#include <string.h>

static uint8_t out[8];
static size_t n;

void setUp(void)
{
    memset(out, 0xCD, sizeof(out));
    n = 99;
}

void tearDown(void) {}

static void test_REQ_SYS_001_decodes_digit_limits(void)
{
    const uint8_t want[] = {0x09, 0xAF, 0xaf, 0x90};
    TEST_ASSERT_EQUAL(HEX_OK, hex_decode("09AFaf90", 8, out, sizeof(out), &n));
    TEST_ASSERT_EQUAL(4, n);
    TEST_ASSERT_EQUAL_HEX8_ARRAY(want, out, 4);
}

static void test_REQ_SYS_001_every_byte(void)
{
    for (unsigned v = 0; v < 256U; v++) {
        char text[3];
        snprintf(text, sizeof(text), (v % 2U) ? "%02x" : "%02X", v);
        TEST_ASSERT_EQUAL(HEX_OK, hex_decode(text, 2, out, 1, &n));
        TEST_ASSERT_EQUAL_HEX8(v, out[0]);
    }
}

static void test_REQ_SYS_002_rejects_every_other_character(void)
{
    for (int c = -128; c < 128; c++) {
        const char text[2] = {'0', (char)c};
        const char swapped[2] = {(char)c, '0'};
        const int valid = (c > 0) && (strchr("0123456789abcdefABCDEF", c) != NULL);
        const hex_result_t want = valid ? HEX_OK : HEX_ERR_FORMAT;
        TEST_ASSERT_EQUAL(want, hex_decode(text, 2, out, 1, &n));
        TEST_ASSERT_EQUAL(valid ? 1 : 0, n);
        TEST_ASSERT_EQUAL(want, hex_decode(swapped, 2, out, 1, &n));
    }
}

static void test_REQ_SYS_002_rejects_bad_sizes_and_arguments(void)
{
    TEST_ASSERT_EQUAL(HEX_OK, hex_decode("", 0, out, 0, &n));
    TEST_ASSERT_EQUAL(0, n);
    TEST_ASSERT_EQUAL(HEX_ERR_FORMAT, hex_decode("123", 3, out, sizeof(out), &n));
    TEST_ASSERT_EQUAL(HEX_ERR_NO_SPACE, hex_decode("1234", 4, out, 1, &n));
    TEST_ASSERT_EQUAL_HEX8(0xCD, out[0]);
    TEST_ASSERT_EQUAL(HEX_ERR_ARG, hex_decode(NULL, 2, out, 1, &n));
    TEST_ASSERT_EQUAL(HEX_ERR_ARG, hex_decode("12", 2, NULL, 1, &n));
    TEST_ASSERT_EQUAL(HEX_ERR_ARG, hex_decode("12", 2, out, 1, NULL));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_REQ_SYS_001_decodes_digit_limits);
    RUN_TEST(test_REQ_SYS_001_every_byte);
    RUN_TEST(test_REQ_SYS_002_rejects_every_other_character);
    RUN_TEST(test_REQ_SYS_002_rejects_bad_sizes_and_arguments);
    return UNITY_END();
}
