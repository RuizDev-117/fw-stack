/**
 * @file timeutil.h
 * @brief Wrap-safe millisecond tick arithmetic for 32-bit tick counters.
 */
#pragma once

#include <stdbool.h>
#include <stdint.h>

/**
 * @brief Milliseconds elapsed from `since` to `now`, correct across one counter wrap.
 * @param[in] now   Current tick, ms.
 * @param[in] since Earlier tick, ms.
 * @return Elapsed time, ms. Valid for intervals below 2^32 ms (~49.7 days).
 * @note Reentrant. Safe in ISR.
 */
uint32_t time_elapsed_ms(uint32_t now, uint32_t since);

/**
 * @brief Tells whether a timeout started at `start` has expired.
 * @param[in] now        Current tick, ms.
 * @param[in] start      Tick when the timeout started, ms.
 * @param[in] timeout_ms Timeout length, ms.
 * @return true when at least `timeout_ms` have elapsed.
 * @note Reentrant. Safe in ISR. Never compare ticks with `now > deadline`: it fails at wrap.
 */
bool time_expired(uint32_t now, uint32_t start, uint32_t timeout_ms);
