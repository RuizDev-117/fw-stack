# Host test build for hardware-independent firmware code.
# Compiles FW_CORE_DIRS with the PC toolchain and runs unit, property and fuzz tests.
# Usage (from test/host): cmake --preset host && cmake --build --preset host && ctest --preset host
cmake_minimum_required(VERSION 3.25)
project(fw_host_tests C CXX)

set(FW_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../.." CACHE PATH "Firmware project root")
set(FW_CORE_DIRS "core" CACHE STRING "Hardware-independent source dirs, relative to FW_ROOT (;-separated)")
option(FW_FUZZ "Build libFuzzer targets instead of unit tests (requires clang)" OFF)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

include(cmake/warnings.cmake)

# --- Code under test -------------------------------------------------------
set(fw_sources "")
set(fw_includes "")
foreach(dir IN LISTS FW_CORE_DIRS)
  file(GLOB_RECURSE dir_sources CONFIGURE_DEPENDS "${FW_ROOT}/${dir}/*.c" "${FW_ROOT}/${dir}/*.cpp")
  list(APPEND fw_sources ${dir_sources})
  list(APPEND fw_includes "${FW_ROOT}/${dir}")
  if(EXISTS "${FW_ROOT}/${dir}/include")
    list(APPEND fw_includes "${FW_ROOT}/${dir}/include")
  endif()
endforeach()
if(NOT fw_sources)
  message(FATAL_ERROR "No sources found in FW_CORE_DIRS='${FW_CORE_DIRS}' under ${FW_ROOT}")
endif()

add_library(fw_core STATIC ${fw_sources})
target_include_directories(fw_core PUBLIC ${fw_includes})
fw_apply_warnings(fw_core)

if(FW_FUZZ)
  # --- Fuzz targets: one executable per fuzz/fuzz_* ------------------------
  if(NOT CMAKE_C_COMPILER_ID MATCHES "Clang")
    message(FATAL_ERROR "FW_FUZZ requires clang (libFuzzer)")
  endif()
  target_compile_options(fw_core PRIVATE -fsanitize=fuzzer-no-link)
  file(GLOB fuzz_sources CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/fuzz/fuzz_*.c" "${CMAKE_CURRENT_SOURCE_DIR}/fuzz/fuzz_*.cpp")
  foreach(src IN LISTS fuzz_sources)
    get_filename_component(name "${src}" NAME_WE)
    add_executable(${name} "${src}")
    target_link_libraries(${name} PRIVATE fw_core)
    target_compile_options(${name} PRIVATE -fsanitize=fuzzer)
    target_link_options(${name} PRIVATE -fsanitize=fuzzer)
  endforeach()
else()
  # --- Unit and property tests: one executable per unit/test_* -------------
  include(FetchContent)
  FetchContent_Declare(unity
    GIT_REPOSITORY https://github.com/ThrowTheSwitch/Unity.git
    GIT_TAG v2.7.0
    GIT_SHALLOW TRUE)
  FetchContent_MakeAvailable(unity)

  enable_testing()
  file(GLOB test_sources CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/unit/test_*.c" "${CMAKE_CURRENT_SOURCE_DIR}/unit/test_*.cpp")
  foreach(src IN LISTS test_sources)
    get_filename_component(name "${src}" NAME_WE)
    add_executable(${name} "${src}")
    target_link_libraries(${name} PRIVATE fw_core unity)
    fw_apply_test_warnings(${name})
    add_test(NAME ${name} COMMAND ${name})
  endforeach()
endif()
