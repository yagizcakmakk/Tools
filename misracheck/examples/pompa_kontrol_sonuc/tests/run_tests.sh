#!/bin/sh
# builds and runs all tests: ./run_tests.sh [compiler]
cd "$(dirname "$0")" || exit 1
CC=${1:-gcc}
RC=0
"$CC" -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_adc test_src_adc.c -lm && ./test_src_adc || RC=1
"$CC" -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_command test_src_command.c -lm && ./test_src_command || RC=1
"$CC" -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_legacy test_src_legacy.c -lm && ./test_src_legacy || RC=1
"$CC" -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_main test_src_main.c -lm && ./test_src_main || RC=1
"$CC" -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_pump test_src_pump.c -lm && ./test_src_pump || RC=1
"$CC" -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_ring_buffer test_src_ring_buffer.c -lm && ./test_src_ring_buffer || RC=1
"$CC" -std=c99 -Wall -I"../../pompa_kontrol/include" -o test_src_sensor test_src_sensor.c -lm && ./test_src_sensor || RC=1
exit $RC
