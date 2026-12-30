cmake_minimum_required(VERSION 3.16)
project(el_gaze_native_monitor VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 6.4 REQUIRED COMPONENTS Widgets Network)
find_package(Python3 REQUIRED COMPONENTS Interpreter)

add_executable(el-gaze-native-monitor main.cpp)
target_link_libraries(el-gaze-native-monitor PRIVATE Qt6::Widgets Qt6::Network)
target_compile_options(el-gaze-native-monitor PRIVATE -Wall -Wextra -Wpedantic)

install(TARGETS el-gaze-native-monitor RUNTIME DESTINATION bin)

enable_testing()
add_test(NAME native-monitor-version COMMAND el-gaze-native-monitor --version)
add_test(NAME native-monitor-ipc-smoke
    COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_LIST_DIR}/../../../tests/native_monitor_qt_ipc_smoke.py"
            "$<TARGET_FILE:el-gaze-native-monitor>")
