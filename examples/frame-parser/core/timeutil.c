#include "timeutil.h"

uint32_t time_elapsed_ms(uint32_t now, uint32_t since)
{
    return now - since; /* unsigned subtraction is modulo 2^32: wrap-safe */
}

bool time_expired(uint32_t now, uint32_t start, uint32_t timeout_ms)
{
    return time_elapsed_ms(now, start) >= timeout_ms;
}
