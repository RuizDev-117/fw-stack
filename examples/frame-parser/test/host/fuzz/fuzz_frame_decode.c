/* libFuzzer target: feeds arbitrary bytes to the decoder.
 * Sanitizers catch memory errors and UB; the asserts check invariants that must hold for ANY input. */
#include "frame.h"

#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    frame_decoder_t dec;
    frame_t out;
    frame_decoder_init(&dec);

    for (size_t i = 0; i < size; i++) {
        const frame_result_t r = frame_decode_byte(&dec, data[i], &out);
        assert(r == FRAME_NEED_MORE || r == FRAME_OK || r == FRAME_ERR_LENGTH || r == FRAME_ERR_CRC);
        assert(dec.state <= FRAME_ST_CRC_LO);

        if (r == FRAME_OK) {
            /* Invariant: every delivered frame re-encodes and decodes to itself. */
            assert(out.len <= FRAME_MAX_PAYLOAD);
            uint8_t wire[FRAME_MAX_WIRE_SIZE];
            size_t n = 0;
            assert(frame_encode(out.payload, out.len, wire, sizeof(wire), &n) == FRAME_OK);
            frame_decoder_t dec2;
            frame_t out2;
            frame_decoder_init(&dec2);
            frame_result_t r2 = FRAME_NEED_MORE;
            for (size_t k = 0; k < n; k++) {
                r2 = frame_decode_byte(&dec2, wire[k], &out2);
            }
            assert(r2 == FRAME_OK && out2.len == out.len && memcmp(out2.payload, out.payload, out.len) == 0);
        }
    }
    return 0;
}
