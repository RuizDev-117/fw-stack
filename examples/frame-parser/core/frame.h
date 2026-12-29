/**
 * @file frame.h
 * @brief Byte-stream framing for serial links: SOF, length, payload, CRC-16/CCITT-FALSE.
 *
 * Wire format: `0xA5 | len (1 B) | payload (len B) | crc16 (2 B, big-endian)`.
 * The CRC covers `len` and `payload`.
 */
#pragma once

#include <stddef.h>
#include <stdint.h>

#define FRAME_SOF           0xA5U                                ///< Start-of-frame marker.
#define FRAME_MAX_PAYLOAD   64U                                  ///< Maximum payload length, bytes.
#define FRAME_OVERHEAD      4U                                   ///< SOF + length + CRC, bytes.
#define FRAME_MAX_WIRE_SIZE (FRAME_MAX_PAYLOAD + FRAME_OVERHEAD) ///< Largest encoded frame, bytes.

/** @brief Result of feeding one byte to the decoder or of encoding a frame. */
typedef enum {
    FRAME_NEED_MORE = 0, ///< Byte consumed; no complete frame yet.
    FRAME_OK,            ///< Complete, valid frame available in the output.
    FRAME_ERR_LENGTH,    ///< Length field above FRAME_MAX_PAYLOAD; decoder resynchronises.
    FRAME_ERR_CRC,       ///< CRC mismatch; frame discarded, decoder resynchronises.
    FRAME_ERR_ARG,       ///< Null pointer or invalid argument.
    FRAME_ERR_NO_SPACE,  ///< Output buffer too small.
} frame_result_t;

/** @brief A decoded frame. */
typedef struct {
    uint8_t len;                        ///< Payload length, bytes, 0..FRAME_MAX_PAYLOAD.
    uint8_t payload[FRAME_MAX_PAYLOAD]; ///< Payload bytes; only the first `len` are valid.
} frame_t;

/** @brief Decoder state machine position. */
typedef enum {
    FRAME_ST_WAIT_SOF = 0, ///< Searching for FRAME_SOF.
    FRAME_ST_LEN,          ///< Expecting the length byte.
    FRAME_ST_PAYLOAD,      ///< Collecting payload bytes.
    FRAME_ST_CRC_HI,       ///< Expecting CRC high byte.
    FRAME_ST_CRC_LO,       ///< Expecting CRC low byte.
} frame_state_t;

/** @brief Streaming decoder. Treat as opaque; initialise with frame_decoder_init(). */
typedef struct {
    frame_state_t state; ///< Current state.
    frame_t frame;       ///< Frame under construction.
    uint8_t received;    ///< Payload bytes received so far.
    uint16_t crc_rx;     ///< CRC read from the wire.
} frame_decoder_t;

/**
 * @brief Resets the decoder to search for a new frame.
 * @param[out] dec Decoder to reset.
 * @note Not thread-safe; one decoder per byte stream, owned by one task.
 */
void frame_decoder_init(frame_decoder_t *dec);

/**
 * @brief Feeds one received byte to the decoder.
 * @param[in,out] dec  Decoder initialised with frame_decoder_init().
 * @param[in]     byte Received byte.
 * @param[out]    out  Receives the frame when the result is FRAME_OK; untouched otherwise.
 * @retval FRAME_NEED_MORE  Byte consumed; feed the next one.
 * @retval FRAME_OK         `out` holds a valid frame.
 * @retval FRAME_ERR_LENGTH Length above FRAME_MAX_PAYLOAD; decoder resynchronised.
 * @retval FRAME_ERR_CRC    CRC mismatch; decoder resynchronised.
 * @retval FRAME_ERR_ARG    `dec` or `out` is NULL.
 * @note Task context only. Constant time per byte; no allocation.
 */
frame_result_t frame_decode_byte(frame_decoder_t *dec, uint8_t byte, frame_t *out);

/**
 * @brief Encodes a payload into a wire frame.
 * @param[in]  payload Payload bytes; may be NULL when `len` is 0.
 * @param[in]  len     Payload length, bytes, 0..FRAME_MAX_PAYLOAD.
 * @param[out] buf     Output buffer.
 * @param[in]  cap     Capacity of `buf`, bytes.
 * @param[out] out_len Encoded length, bytes.
 * @retval FRAME_OK           Frame written to `buf`.
 * @retval FRAME_ERR_ARG      NULL pointer or `len` above FRAME_MAX_PAYLOAD.
 * @retval FRAME_ERR_NO_SPACE `cap` below `len + FRAME_OVERHEAD`.
 * @note Reentrant.
 */
frame_result_t frame_encode(const uint8_t *payload, size_t len, uint8_t *buf, size_t cap, size_t *out_len);

/**
 * @brief Computes CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection, no final XOR).
 * @param[in] crc  Running CRC; pass 0xFFFF for a new computation.
 * @param[in] data Input bytes; may be NULL when `len` is 0.
 * @param[in] len  Input length, bytes.
 * @return Updated CRC.
 * @note Reentrant.
 */
uint16_t frame_crc16(uint16_t crc, const uint8_t *data, size_t len);
