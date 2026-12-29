#include "frame.h"

#include <stdbool.h>
#include <string.h>

#define CRC16_INIT 0xFFFFU
#define CRC16_POLY 0x1021U

uint16_t frame_crc16(uint16_t crc, const uint8_t *data, size_t len)
{
    for (size_t i = 0; i < len; i++) {
        crc = (uint16_t)(crc ^ ((uint32_t)data[i] << 8U));
        for (unsigned bit = 0; bit < 8U; bit++) {
            const uint16_t shifted = (uint16_t)((uint32_t)crc << 1U);
            crc = ((crc & 0x8000U) != 0U) ? (uint16_t)(shifted ^ CRC16_POLY) : shifted;
        }
    }
    return crc;
}

void frame_decoder_init(frame_decoder_t *dec)
{
    if (dec == NULL) {
        return;
    }
    memset(dec, 0, sizeof(*dec));
    dec->state = FRAME_ST_WAIT_SOF;
}

static uint16_t frame_crc_of(const frame_t *f)
{
    const uint16_t crc = frame_crc16(CRC16_INIT, &f->len, 1U);
    return frame_crc16(crc, f->payload, f->len);
}

static frame_result_t on_length(frame_decoder_t *dec, uint8_t byte)
{
    if (byte > FRAME_MAX_PAYLOAD) {
        frame_decoder_init(dec);
        return FRAME_ERR_LENGTH;
    }
    dec->frame.len = byte;
    dec->state = (byte == 0U) ? FRAME_ST_CRC_HI : FRAME_ST_PAYLOAD;
    return FRAME_NEED_MORE;
}

static void on_payload(frame_decoder_t *dec, uint8_t byte)
{
    dec->frame.payload[dec->received] = byte;
    dec->received++;
    if (dec->received == dec->frame.len) {
        dec->state = FRAME_ST_CRC_HI;
    }
}

static frame_result_t on_crc_low(frame_decoder_t *dec, uint8_t byte, frame_t *out)
{
    dec->crc_rx |= byte;
    const bool valid = (dec->crc_rx == frame_crc_of(&dec->frame));
    if (valid) {
        *out = dec->frame;
    }
    frame_decoder_init(dec);
    return valid ? FRAME_OK : FRAME_ERR_CRC;
}

frame_result_t frame_decode_byte(frame_decoder_t *dec, uint8_t byte, frame_t *out)
{
    if ((dec == NULL) || (out == NULL)) {
        return FRAME_ERR_ARG;
    }

    switch (dec->state) {
    case FRAME_ST_WAIT_SOF:
        if (byte == FRAME_SOF) {
            dec->state = FRAME_ST_LEN;
        }
        return FRAME_NEED_MORE;
    case FRAME_ST_LEN:
        return on_length(dec, byte);
    case FRAME_ST_PAYLOAD:
        on_payload(dec, byte);
        return FRAME_NEED_MORE;
    case FRAME_ST_CRC_HI:
        dec->crc_rx = (uint16_t)((uint32_t)byte << 8U);
        dec->state = FRAME_ST_CRC_LO;
        return FRAME_NEED_MORE;
    case FRAME_ST_CRC_LO:
        return on_crc_low(dec, byte, out);
    }

    /* Unreachable with a valid state; recover instead of trusting corrupted RAM. */
    frame_decoder_init(dec);
    return FRAME_ERR_ARG;
}

frame_result_t frame_encode(const uint8_t *payload, size_t len, uint8_t *buf, size_t cap, size_t *out_len)
{
    if ((buf == NULL) || (out_len == NULL) || (len > FRAME_MAX_PAYLOAD) || ((payload == NULL) && (len > 0U))) {
        return FRAME_ERR_ARG;
    }
    if (cap < (len + FRAME_OVERHEAD)) {
        return FRAME_ERR_NO_SPACE;
    }

    buf[0] = (uint8_t)FRAME_SOF;
    buf[1] = (uint8_t)len;
    if (len > 0U) {
        memcpy(&buf[2], payload, len);
    }
    const uint16_t crc = frame_crc16(CRC16_INIT, &buf[1], len + 1U);
    buf[len + 2U] = (uint8_t)(crc >> 8);
    buf[len + 3U] = (uint8_t)(crc & 0xFFU);
    *out_len = len + FRAME_OVERHEAD;
    return FRAME_OK;
}
