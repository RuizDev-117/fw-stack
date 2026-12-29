/* Example-based tests: one behaviour per test, named after the requirement it proves. */
#include "frame.h"
#include "unity.h"

#include <string.h>

static frame_decoder_t dec;
static frame_t out;

void setUp(void)
{
    frame_decoder_init(&dec);
    memset(&out, 0, sizeof(out));
}

void tearDown(void) {}

/* Feeds a buffer; returns the first non-NEED_MORE result, or FRAME_NEED_MORE. */
static frame_result_t feed(const uint8_t *buf, size_t len)
{
    for (size_t i = 0; i < len; i++) {
        const frame_result_t r = frame_decode_byte(&dec, buf[i], &out);
        if (r != FRAME_NEED_MORE) {
            return r;
        }
    }
    return FRAME_NEED_MORE;
}

/* REQ-COM-001: a valid frame is decoded with its exact payload. */
static void test_REQ_COM_001_roundtrip(void)
{
    const uint8_t payload[] = {0x01, 0x02, 0xA5, 0xFF};
    uint8_t wire[FRAME_MAX_WIRE_SIZE];
    size_t n = 0;
    TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, sizeof(payload), wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_OK, feed(wire, n));
    TEST_ASSERT_EQUAL_UINT8(sizeof(payload), out.len);
    TEST_ASSERT_EQUAL_UINT8_ARRAY(payload, out.payload, sizeof(payload));
}

/* REQ-COM-001: boundary lengths 0 and FRAME_MAX_PAYLOAD. */
static void test_REQ_COM_001_boundary_lengths(void)
{
    uint8_t payload[FRAME_MAX_PAYLOAD];
    uint8_t wire[FRAME_MAX_WIRE_SIZE];
    size_t n = 0;
    memset(payload, 0x5A, sizeof(payload));

    TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(NULL, 0, wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_OK, feed(wire, n));
    TEST_ASSERT_EQUAL_UINT8(0, out.len);

    TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, FRAME_MAX_PAYLOAD, wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_OK, feed(wire, n));
    TEST_ASSERT_EQUAL_UINT8(FRAME_MAX_PAYLOAD, out.len);
}

/* REQ-COM-002: a corrupted frame is rejected and never delivered. */
static void test_REQ_COM_002_crc_error(void)
{
    const uint8_t payload[] = {0x10, 0x20};
    uint8_t wire[FRAME_MAX_WIRE_SIZE];
    size_t n = 0;
    TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, sizeof(payload), wire, sizeof(wire), &n));
    wire[2] ^= 0x01U;
    TEST_ASSERT_EQUAL(FRAME_ERR_CRC, feed(wire, n));
    TEST_ASSERT_EQUAL_UINT8(0, out.len);
}

/* REQ-COM-003: a length above the maximum is rejected without writing past the buffer. */
static void test_REQ_COM_003_oversized_length(void)
{
    const uint8_t wire[] = {FRAME_SOF, (uint8_t)(FRAME_MAX_PAYLOAD + 1U)};
    TEST_ASSERT_EQUAL(FRAME_ERR_LENGTH, feed(wire, sizeof(wire)));
}

/* REQ-COM-004: the decoder resynchronises after garbage and after an error. */
static void test_REQ_COM_004_resync_after_garbage(void)
{
    const uint8_t payload[] = {0x42};
    uint8_t wire[FRAME_MAX_WIRE_SIZE];
    size_t n = 0;
    const uint8_t garbage[] = {0x00, 0x13, 0x37, 0xFF};
    TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, sizeof(payload), wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_NEED_MORE, feed(garbage, sizeof(garbage)));
    TEST_ASSERT_EQUAL(FRAME_OK, feed(wire, n));
    TEST_ASSERT_EQUAL_UINT8(0x42, out.payload[0]);
}

/* REQ-COM-004: a length error must not leave the decoder stuck; the next frame is decoded. */
static void test_REQ_COM_004_recovers_after_length_error(void)
{
    const uint8_t bad[] = {FRAME_SOF, 0xFF};
    const uint8_t payload[] = {0x07};
    uint8_t wire[FRAME_MAX_WIRE_SIZE];
    size_t n = 0;
    TEST_ASSERT_EQUAL(FRAME_ERR_LENGTH, feed(bad, sizeof(bad)));
    TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, sizeof(payload), wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_OK, feed(wire, n));
    TEST_ASSERT_EQUAL_UINT8(0x07, out.payload[0]);
}

/* REQ-COM-004: init must fully reset a decoder holding garbage (uninitialised stack memory). */
static void test_REQ_COM_004_init_resets_garbage_state(void)
{
    const uint8_t payload[] = {0x33, 0x44};
    uint8_t wire[FRAME_MAX_WIRE_SIZE];
    size_t n = 0;
    memset(&dec, 0xCD, sizeof(dec));
    frame_decoder_init(&dec);
    TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, sizeof(payload), wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_OK, feed(wire, n));
    TEST_ASSERT_EQUAL_UINT8(2, out.len);
}

/* REQ-SYS-002: a corrupted state value (RAM fault) is detected and the decoder recovers. */
static void test_REQ_SYS_002_recovers_from_corrupted_state(void)
{
    const uint8_t payload[] = {0x99};
    uint8_t wire[FRAME_MAX_WIRE_SIZE];
    size_t n = 0;
    dec.state = (frame_state_t)0x7F;
    TEST_ASSERT_EQUAL(FRAME_ERR_ARG, frame_decode_byte(&dec, 0x00, &out));
    TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, sizeof(payload), wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_OK, feed(wire, n));
}

static void test_encode_rejects_invalid_arguments(void)
{
    uint8_t wire[FRAME_MAX_WIRE_SIZE];
    size_t n = 0;
    const uint8_t one = 1;
    TEST_ASSERT_EQUAL(FRAME_ERR_ARG, frame_encode(NULL, 1, wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_ERR_ARG, frame_encode(&one, FRAME_MAX_PAYLOAD + 1U, wire, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_ERR_ARG, frame_encode(&one, 1, NULL, sizeof(wire), &n));
    TEST_ASSERT_EQUAL(FRAME_ERR_NO_SPACE, frame_encode(&one, 1, wire, 4, &n));
    TEST_ASSERT_EQUAL(FRAME_ERR_ARG, frame_decode_byte(NULL, 0, &out));
}

static void test_crc_known_vector(void)
{
    /* CRC-16/CCITT-FALSE check value for "123456789" is 0x29B1. */
    const uint8_t data[] = "123456789";
    TEST_ASSERT_EQUAL_HEX16(0x29B1, frame_crc16(0xFFFF, data, 9));
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_REQ_COM_001_roundtrip);
    RUN_TEST(test_REQ_COM_001_boundary_lengths);
    RUN_TEST(test_REQ_COM_002_crc_error);
    RUN_TEST(test_REQ_COM_003_oversized_length);
    RUN_TEST(test_REQ_COM_004_resync_after_garbage);
    RUN_TEST(test_REQ_COM_004_recovers_after_length_error);
    RUN_TEST(test_REQ_COM_004_init_resets_garbage_state);
    RUN_TEST(test_REQ_SYS_002_recovers_from_corrupted_state);
    RUN_TEST(test_encode_rejects_invalid_arguments);
    RUN_TEST(test_crc_known_vector);
    return UNITY_END();
}
