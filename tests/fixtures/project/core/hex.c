#include "hex.h"

#include <stdbool.h>

static bool digit_value(char c, uint8_t *value)
{
    if ((c >= '0') && (c <= '9')) {
        *value = (uint8_t)(c - '0');
        return true;
    }
    if ((c >= 'a') && (c <= 'f')) {
        *value = (uint8_t)(c - 'a' + 10);
        return true;
    }
    if ((c >= 'A') && (c <= 'F')) {
        *value = (uint8_t)(c - 'A' + 10);
        return true;
    }
    return false;
}

hex_result_t hex_decode(const char *text, size_t len, uint8_t *out, size_t cap, size_t *out_len)
{
    if ((text == NULL) || (out == NULL) || (out_len == NULL)) {
        return HEX_ERR_ARG;
    }
    *out_len = 0;
    if ((len % 2U) != 0U) {
        return HEX_ERR_FORMAT;
    }
    if (cap < (len / 2U)) {
        return HEX_ERR_NO_SPACE;
    }
    for (size_t i = 0; i < (len / 2U); i++) {
        uint8_t high = 0;
        uint8_t low = 0;
        if (!digit_value(text[2U * i], &high) || !digit_value(text[(2U * i) + 1U], &low)) {
            return HEX_ERR_FORMAT;
        }
        out[i] = (uint8_t)((high * 16U) + low);
    }
    *out_len = len / 2U;
    return HEX_OK;
}
