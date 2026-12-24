@echo off
rem Derler ve calistirir / builds and runs. Kullanim: run_tests.bat [gcc|clang]
cd /d "%~dp0"
set CC=%1
if "%CC%"=="" set CC=gcc
set RC=0
%CC% -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_adc.exe test_src_adc.c -lm && test_src_adc.exe || set RC=1
%CC% -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_command.exe test_src_command.c -lm && test_src_command.exe || set RC=1
%CC% -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_legacy.exe test_src_legacy.c -lm && test_src_legacy.exe || set RC=1
%CC% -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_main.exe test_src_main.c -lm && test_src_main.exe || set RC=1
%CC% -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_pump.exe test_src_pump.c -lm && test_src_pump.exe || set RC=1
%CC% -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_ring_buffer.exe test_src_ring_buffer.c -lm && test_src_ring_buffer.exe || set RC=1
%CC% -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_sensor.exe test_src_sensor.c -lm && test_src_sensor.exe || set RC=1
exit /b %RC%
