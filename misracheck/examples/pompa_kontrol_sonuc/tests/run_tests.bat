@echo off
rem Derler ve calistirir / builds and runs. Kullanim: run_tests.bat [gcc / clang / py -3 -m ziglang cc]
cd /d "%~dp0"
set CC=%*
set RC=0
if defined CC goto run
where gcc >nul 2>nul && set CC=gcc&& goto run
where clang >nul 2>nul && set CC=clang&& goto run
py -3 -m ziglang version >nul 2>nul && set CC=py -3 -m ziglang cc&& goto run
echo Derleyici bulunamadi. Kurmak icin: py -3 -m pip install ziglang
echo No compiler found. To install one: py -3 -m pip install ziglang
pause
exit /b 2
:run
%CC% -std=c99 -Wall -D__USE_MINGW_ANSI_STDIO=1 -I"../../pompa_kontrol/include" -o test_src_adc.exe test_src_adc.c -lm && test_src_adc.exe || set RC=1
%CC% -std=c99 -Wall -D__USE_MINGW_ANSI_STDIO=1 -I"../../pompa_kontrol/include" -o test_src_command.exe test_src_command.c -lm && test_src_command.exe || set RC=1
%CC% -std=c99 -Wall -D__USE_MINGW_ANSI_STDIO=1 -I"../../pompa_kontrol/include" -o test_src_legacy.exe test_src_legacy.c -lm && test_src_legacy.exe || set RC=1
%CC% -std=c99 -Wall -D__USE_MINGW_ANSI_STDIO=1 -I"../../pompa_kontrol/include" -o test_src_main.exe test_src_main.c -lm && test_src_main.exe || set RC=1
%CC% -std=c99 -Wall -D__USE_MINGW_ANSI_STDIO=1 -I"../../pompa_kontrol/include" -o test_src_pump.exe test_src_pump.c -lm && test_src_pump.exe || set RC=1
%CC% -std=c99 -Wall -D__USE_MINGW_ANSI_STDIO=1 -I"../../pompa_kontrol/include" -o test_src_ring_buffer.exe test_src_ring_buffer.c -lm && test_src_ring_buffer.exe || set RC=1
%CC% -std=c99 -Wall -D__USE_MINGW_ANSI_STDIO=1 -I"../../pompa_kontrol/include" -o test_src_sensor.exe test_src_sensor.c -lm && test_src_sensor.exe || set RC=1
exit /b %RC%
