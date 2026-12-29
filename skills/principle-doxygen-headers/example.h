/**
 * @file ringbuf.h
 * @brief Fixed-capacity byte FIFO for passing data between one producer and one consumer.
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define RINGBUF_CAPACITY 256U ///< Storage size, bytes; usable capacity is RINGBUF_CAPACITY - 1.

/** @brief Result codes. */
typedef enum {
    RINGBUF_OK = 0,   ///< Success.
    RINGBUF_ERR_ARG,  ///< NULL pointer or zero length.
    RINGBUF_ERR_FULL, ///< Not enough free space; nothing written.
} ringbuf_err_t;

/** @brief Ring buffer instance. Treat as opaque; initialise with ringbuf_init(). */
typedef struct {
    uint8_t data[RINGBUF_CAPACITY]; ///< Storage.
    volatile size_t head;           ///< Next write index, owned by the producer.
    volatile size_t tail;           ///< Next read index, owned by the consumer.
} ringbuf_t;

/**
 * @brief Empties the buffer.
 * @param[out] rb Buffer to reset.
 * @note Call before the producer and consumer start. Not thread-safe.
 */
void ringbuf_init(ringbuf_t *rb);

/**
 * @brief Writes all of `len` bytes, or nothing.
 * @param[in,out] rb  Buffer initialised with ringbuf_init().
 * @param[in]     src Bytes to write.
 * @param[in]     len Number of bytes, 1..RINGBUF_CAPACITY - 1.
 * @retval RINGBUF_OK       All bytes written.
 * @retval RINGBUF_ERR_ARG  `rb` or `src` is NULL, or `len` is 0.
 * @retval RINGBUF_ERR_FULL Less than `len` bytes free; buffer unchanged.
 * @note Producer side only. Safe in an ISR when the consumer is a single task. Constant time per byte.
 */
ringbuf_err_t ringbuf_write(ringbuf_t *rb, const uint8_t *src, size_t len);

/**
 * @brief Reads up to `cap` bytes.
 * @param[in,out] rb  Buffer initialised with ringbuf_init().
 * @param[out]    dst Destination.
 * @param[in]     cap Capacity of `dst`, bytes.
 * @return Number of bytes read, 0..cap; 0 when empty or on invalid arguments.
 * @note Consumer side only. Never blocks.
 */
size_t ringbuf_read(ringbuf_t *rb, uint8_t *dst, size_t cap);

/**
 * @brief Tells whether the buffer holds no data.
 * @param[in] rb Buffer initialised with ringbuf_init().
 * @return true when empty or `rb` is NULL.
 * @note Either side. The answer may be stale by the time it is used.
 */
bool ringbuf_is_empty(const ringbuf_t *rb);
