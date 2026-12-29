# Warning sets. Production code gets the strict set; use the same flags in the firmware build.

set(FW_STRICT_WARNINGS
  -Wall -Wextra -Wpedantic
  -Wshadow -Wconversion -Wsign-conversion
  -Wcast-align -Wcast-qual
  -Wswitch-enum -Wundef -Wdouble-promotion
  -Wformat=2 -Wnull-dereference
  $<$<COMPILE_LANGUAGE:C>:-Wstrict-prototypes>
  $<$<COMPILE_LANGUAGE:C>:-Wmissing-prototypes>
  $<$<COMPILE_LANGUAGE:CXX>:-Wold-style-cast>
  $<$<COMPILE_LANGUAGE:CXX>:-Wnon-virtual-dtor>
  -Werror)

function(fw_apply_warnings target)
  target_compile_options(${target} PRIVATE ${FW_STRICT_WARNINGS})
endfunction()

# Tests: strict enough to catch mistakes, relaxed where test frameworks need it.
function(fw_apply_test_warnings target)
  target_compile_options(${target} PRIVATE -Wall -Wextra -Wshadow -Werror)
endfunction()
