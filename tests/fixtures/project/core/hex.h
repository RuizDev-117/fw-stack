/**
 * @file hex.h
 * @brief Decodes hexadecimal text into bytes.
 */
#pragma once

#include <stddef.h>
#include <stdint.h>

/** @brief Result codes. */
typedef enum {
    HEX_OK = 0,       ///< Success.
    HEX_ERR_ARG,      ///< NULL pointer.
    HEX_ERR_FORMAT,   ///< Odd length or a character that is not a hexadecimal digit.
    HEX_ERR_NO_SPACE, ///< Output buffer too small.
} hex_result_t;

/**
 * @brief Converts pairs of hexadecimal digits to bytes.
 * @param[in]  text Digits, upper or lower case; no terminator needed.
 * @param[in]  len  Number of characters.
 * @param[out] out  Decoded bytes; content is undefined on error.
 * @param[in]  cap  Capacity of `out`, bytes.
 * @param[out] out_len Bytes written; 0 on error.
 * @retval HEX_OK           All characters decoded.
 * @retval HEX_ERR_ARG      `text`, `out` or `out_len` is NULL.
 * @retval HEX_ERR_FORMAT   Odd `len` or invalid character.
 * @retval HEX_ERR_NO_SPACE `cap` below `len / 2`.
 * @note Reentrant.
 */
hex_result_t hex_decode(const char *text, size_t len, uint8_t *out, size_t cap, size_t *out_len);
