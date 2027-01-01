cmake_minimum_required(VERSION 3.21)
project(GLIKAVPN VERSION 0.2.0 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(GLIKA_BUILD_HOST_TESTS "Build host-side unit tests" ON)
option(GLIKA_BUILD_QT_APP "Build Qt Quick app when Qt 6 is available" ON)

add_library(glika_core src/core/VpnStatus.cpp)
target_include_directories(glika_core PUBLIC src)

if(GLIKA_BUILD_HOST_TESTS)
    enable_testing()
    add_executable(glika_core_tests tests/VpnStatusTests.cpp)
    target_link_libraries(glika_core_tests PRIVATE glika_core)
    add_test(NAME glika_core_tests COMMAND glika_core_tests)
endif()

if(GLIKA_BUILD_QT_APP)
    find_package(Qt6 QUIET COMPONENTS Core Gui Qml Quick)
    if(Qt6_FOUND)
        qt_standard_project_setup()
        qt_add_executable(glikavpn
            src/main.cpp
            src/app/AppController.cpp
            src/app/AppController.h
        )
        qt_add_qml_module(glikavpn URI GlikaVPN VERSION 1.0
            QML_FILES qml/Main.qml)
        target_link_libraries(glikavpn PRIVATE
            glika_core Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick)
    else()
        message(STATUS "Qt 6 not found; skipping Qt app target. Host tests remain available.")
    endif()
endif()
