/* Property-based tests: invariants checked over thousands of generated inputs.
 * The generator is seeded; a failure prints the seed and iteration so it can be replayed. */
#include "frame.h"
#include "unity.h"

#include <stdio.h>
#include <string.h>

#define ITERATIONS 20000U

static uint32_t rng_state;

static uint32_t rng(void) /* xorshift32: deterministic, no libc dependency */
{
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 17;
    rng_state ^= rng_state << 5;
    return rng_state;
}

static size_t rand_payload(uint8_t *p)
{
    const size_t len = rng() % (FRAME_MAX_PAYLOAD + 1U);
    for (size_t i = 0; i < len; i++) {
        p[i] = (uint8_t)rng();
    }
    return len;
}

void setUp(void)
{
    rng_state = 0xC0FFEEU;
}
void tearDown(void) {}

/* REQ-COM-001 property: decode(encode(p)) == p for every payload. */
static void test_REQ_COM_001_roundtrip_property(void)
{
    frame_decoder_t dec;
    frame_t out;
    uint8_t payload[FRAME_MAX_PAYLOAD];
    uint8_t wire[FRAME_MAX_WIRE_SIZE];

    for (uint32_t it = 0; it < ITERATIONS; it++) {
        const size_t len = rand_payload(payload);
        size_t n = 0;
        TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, len, wire, sizeof(wire), &n));
        frame_decoder_init(&dec);
        frame_result_t r = FRAME_NEED_MORE;
        for (size_t i = 0; i < n; i++) {
            r = frame_decode_byte(&dec, wire[i], &out);
        }
        char msg[48];
        snprintf(msg, sizeof(msg), "iteration %u", (unsigned)it);
        TEST_ASSERT_EQUAL_MESSAGE(FRAME_OK, r, msg);
        TEST_ASSERT_EQUAL_UINT8_MESSAGE(len, out.len, msg);
        if (len > 0U) {
            TEST_ASSERT_EQUAL_UINT8_ARRAY_MESSAGE(payload, out.payload, len, msg);
        }
    }
}

/* REQ-COM-002 property: any single-bit error in len, payload or CRC is never delivered as valid. */
static void test_REQ_COM_002_single_bit_errors_detected(void)
{
    frame_decoder_t dec;
    frame_t out;
    uint8_t payload[FRAME_MAX_PAYLOAD];
    uint8_t wire[FRAME_MAX_WIRE_SIZE];

    for (uint32_t it = 0; it < ITERATIONS; it++) {
        const size_t len = rand_payload(payload);
        size_t n = 0;
        TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, len, wire, sizeof(wire), &n));
        const size_t byte = 1U + (rng() % (n - 1U)); /* skip SOF: flipping it only delays sync */
        wire[byte] ^= (uint8_t)(1U << (rng() % 8U));

        frame_decoder_init(&dec);
        for (size_t i = 0; i < n; i++) {
            char msg[64];
            snprintf(msg, sizeof(msg), "iteration %u, flipped byte %u", (unsigned)it, (unsigned)byte);
            TEST_ASSERT_NOT_EQUAL_MESSAGE(FRAME_OK, frame_decode_byte(&dec, wire[i], &out), msg);
        }
    }
}

/* REQ-COM-004 property: after any garbage prefix, the next valid frame is still found. */
static void test_REQ_COM_004_resync_property(void)
{
    frame_decoder_t dec;
    frame_t out;
    uint8_t payload[FRAME_MAX_PAYLOAD];
    uint8_t wire[FRAME_MAX_WIRE_SIZE];

    for (uint32_t it = 0; it < ITERATIONS; it++) {
        frame_decoder_init(&dec);
        /* Garbage without SOF: a SOF inside garbage can legally swallow the next frame. */
        const size_t garbage_len = rng() % 32U;
        for (size_t i = 0; i < garbage_len; i++) {
            uint8_t g = (uint8_t)rng();
            g = (g == FRAME_SOF) ? 0x00U : g;
            (void)frame_decode_byte(&dec, g, &out);
        }
        const size_t len = rand_payload(payload);
        size_t n = 0;
        TEST_ASSERT_EQUAL(FRAME_OK, frame_encode(payload, len, wire, sizeof(wire), &n));
        frame_result_t r = FRAME_NEED_MORE;
        for (size_t i = 0; i < n; i++) {
            r = frame_decode_byte(&dec, wire[i], &out);
        }
        TEST_ASSERT_EQUAL_MESSAGE(FRAME_OK, r, "valid frame lost after garbage prefix");
    }
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_REQ_COM_001_roundtrip_property);
    RUN_TEST(test_REQ_COM_002_single_bit_errors_detected);
    RUN_TEST(test_REQ_COM_004_resync_property);
    return UNITY_END();
}
