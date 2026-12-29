#include "hex.h"

#include <assert.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    uint8_t out[16];
    size_t n = 0;
    const hex_result_t r = hex_decode((const char *)data, size, out, sizeof(out), &n);
    assert((r == HEX_OK) ? (n == size / 2U) : ((r == HEX_ERR_ARG) || (n == 0U)));
    assert(n <= sizeof(out));
    return 0;
}
