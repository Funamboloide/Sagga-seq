#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# All SAGGA SEQ tests that run on a computer (no FM-1, no Launchpads, no toolchain needed): C compiler + Python 3.
#   sh tests/run_sagga_tests.sh            add  FUZZ=60  for more random runs, SANITIZE=1 for ASan + UBSan
set -e
cd "$(dirname "$0")/.."
mkdir -p build
# 0.20.9: step LABEL head|tail N COMMAND...: the command's output through head / tail, and its exit code kept: a test
# that fails, or does not even start, is said and makes the suite fail at the end (the pipes used to hide it: `python3
# x.py | tail -1` is tail's exit code, and the suite ended with 0 whatever had happened)
FAILED=""
step() {
    label=$1; how=$2; n=$3; shift 3
    if "$@" > build/step.out 2>&1; then rc=0; else rc=$?; fi
    if [ "$how" = head ]; then head -n "$n" build/step.out; else tail -n "$n" build/step.out; fi
    if [ "$rc" != 0 ]; then
        echo "FAIL: $label (exit $rc)"; FAILED="$FAILED [$label]"
        grep -n "FAIL" build/step.out | head -n 12 | cut -c1-400      # 0.33: which checks (the next step writes over the output)
    fi
}
cc -std=c11 -Wall -Wextra -Werror -Ifirmware/src tests/sagga_core_tests.c firmware/src/sagga_seq_core.c firmware/src/sagga_beats.c -o build/sagga_core_tests
step "core" tail 1 build/sagga_core_tests
# 0.40: the same once more with ASan + UBSan, when this compiler has them. The test of 0.32.1 asks for the name of a chord
# shape there is not, and it passed: the chord's quality was read past the end of the table of the shapes (0.29-0.39), from
# whatever lay after it - nothing a run without them can see
if echo 'int main(void){return 0;}' | cc -fsanitize=address,undefined -x c - -o build/san_probe 2>/dev/null && build/san_probe; then
    cc -std=c11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -Ifirmware/src tests/sagga_core_tests.c firmware/src/sagga_seq_core.c firmware/src/sagga_beats.c -o build/sagga_core_san
    step "core san" tail 1 build/sagga_core_san
else echo "core san: skipped (this compiler has no ASan + UBSan)"; fi
# 0.32.1: every table of the firmware declared with a size has that many elements - the compiler counts them in a copy of
# the sources (0.29 brought four chord shapes and the table of their names kept its 32: four null pointers, read on ARP 5)
step "tables" tail 1 python3 tests/sagga_tables.py
# 0.28: twelve tracks, six notes, eight lanes - and the image still 0.27's: 0.27 (its core from git) opens what 0.28
# saves, 0.28 what 0.27 saves again, and a 0.27 project of sixteen tracks keeps its first twelve
step "compat 0.27" tail 2 sh tests/sagga_compat27.sh
# 0.29: 22 genres - and the image still keeps 0.28's numbers: 0.28 (its core from git) opens what 0.29 saves (BALANI as
# AFRO HOUSE), 0.29 what 0.28 saves again (AFRO HOUSE as GQOM), and a 0.28 project in each of its 25 genres opens where
# that genre went
step "compat 0.28" tail 2 sh tests/sagga_compat28.sh
# 0.30: 32 scenes, a song of 128, 16 snapshots, 3072 tape events - the image keeps 0.29's layout and chunk 6 the rest:
# 0.29 (its core from git) opens what 0.30 saves, 0.30 what 0.29 saves, and a project with nothing 0.29 lacks is saved
# by both byte for byte
step "compat 0.29" tail 1 sh tests/sagga_compat29.sh
# 0.31: an LFO may aim at a GROUP of tracks (target 16-19) - the image is 0.30's: 0.30 (its core from git) opens what 0.31
# saves (a group's LFO on T1 and off), 0.31 what 0.30 saves, and a project without one is saved by both byte for byte
step "compat 0.30" tail 1 sh tests/sagga_compat30.sh
# 0.32: the MASTER knob's fourth job, the ENERGY (live.master_fn 3) - the image is 0.31's: 0.31 (its core from git) opens
# what 0.32 saves (the knob on the TEMPO), 0.32 what 0.31 saves, and a project without it is saved by both byte for byte
step "compat 0.31" tail 1 sh tests/sagga_compat31.sh
# 0.41: what each pattern was loaded as and whether it waits to be heard is chunk 9, which 0.40.0 skips: 0.40.0 (its core
# from git) opens what 0.41 saves (the patterns' genres kept, nothing waits), 0.41 what 0.40.0 saves, and a project
# that says none of it is saved by both byte for byte
step "compat 0.40" tail 1 sh tests/sagga_compat40.sh
# 0.23: the THEORY engines (parts made from the rules of a genre, not loaded). First the rules counted from the library
# (0.29: 16 genres: firmware/src/sagga_theory_data.h and its sheet docs/TEORIA-GENERI.md are what tools/theory/gen_rules.py
# makes of the library as it is now), then what the engines promise over many seeds in the 22 genres and FREE, then the
# sheet of the rules written by hand (docs/TEORIA.md) against the tables it is written from
step "theory counted" tail 1 python3 tools/theory/gen_rules.py --check
cc -std=c11 -O2 -Wall -Wextra -Werror -Ifirmware/src tests/sagga_theory_tests.c firmware/src/sagga_seq_core.c firmware/src/sagga_beats.c -o build/sagga_theory_tests
step "theory" tail 1 build/sagga_theory_tests "${THEORY_SEEDS:-150}"
step "theory rules" tail 1 python3 tools/theory/regole.py --check docs/TEORIA.md
# the JieLi library divides 64-bit numbers without a sign only (__udivdi3; no __divdi3 / __moddi3): no int64_t in the firmware
if grep -n '[^u]int64_t' firmware/src/*.c firmware/src/*.h firmware/hal/*.c firmware/hal/*.h 2>/dev/null | grep -v 'sagga_test.c'; then
    echo "firmware 64-bit: FAIL, a signed 64-bit number (the JieLi link has no __divdi3)"; exit 1
else echo "firmware 64-bit: no signed 64-bit numbers"; fi
# 0.20.9: the two builds of the FM-1 itself (the app without DINGHY_HOST, the update loader: both include usb.c) are
# compiled by GitHub only; here they must at least parse, with this computer's clang as a 32-bit bare-metal compiler
# (0.20.9's first push did not build: a line of usb.c the loader could not compile)
if command -v clang >/dev/null 2>&1 && echo 'int x;' | clang --target=armv7m-none-eabi -ffreestanding -fsyntax-only -x c - 2>/dev/null; then
    TF="--target=armv7m-none-eabi -ffreestanding -fsyntax-only -Os -fno-builtin -Wall -Wno-unused-function -Werror -Ifirmware/hal -Ifirmware/src"
    # shellcheck disable=SC2086
    if clang $TF firmware/loader/loader.c && clang $TF -Ifirmware/gen '-DFELUCCA_ID="FM-1_950"' '-DAPP_VER="0.0"' firmware/src/dinghy.c &&
       clang $TF firmware/src/sagga_theory.c; then            # (0.23: the THEORY engines are in the app; alone too, as the Pi's tools build them)
        echo "firmware target builds: the app and the update loader parse (clang, no toolchain)"
    else echo "firmware target builds: FAIL"; exit 1; fi
else echo "firmware target builds: skipped (no clang with an ARM target)"; fi
# 0.22: the build's own rule that every hardware register is touched in firmware/hal only (tools/build.py checks it
# after compiling, so on GitHub only: 0.22's first push failed there on a line of lcd.c nothing here had looked at)
if python3 -c "import sys; sys.path.insert(0, 'tools'); import build; e = build.mmio_check(); print('\n'.join(e)) if e else None; sys.exit(1 if e else 0)"; then
    echo "firmware registers: touched in hal/ only"
else echo "firmware registers: FAIL (a register outside firmware/hal)"; exit 1; fi
cc -O2 -w -Ifirmware/src -Ifirmware/hal tests/usb_desc_test.c -o build/usb_desc_test
step "usb descriptors" tail 1 build/usb_desc_test
# 0.41.1: the frame the USB has ready, whose it is by one look at the flag (frame_poll.h) - usb.c's own code, the
# interrupt fired at every moment: the app's frame reaches the app (with the two looks of 0.41.0 it was lost between them)
cc -O2 -w -Ifirmware/src -Ifirmware/hal tests/sagga_frame_poll.c -o build/sagga_frame_poll
step "frame poll" tail 1 build/sagga_frame_poll
if python3 tools/gen_progs.py --check; then echo "gen_progs: the stock progressions are up to date"; else echo "FAIL: gen_progs"; FAILED="$FAILED [gen_progs]"; fi
step "bridge" tail 1 python3 tests/sagga_bridge_tests.py
step "pilota" tail 1 python3 tests/sagga_pilota_tests.py                 # the pilot (0.42; 0.44: on the journey's moves): its plan, the real firmware
step "giardino" tail 1 python3 tests/sagga_giardino_tests.py             # the garden (0.44: the humus of the set): its seeds, its mind, its process, and the
                                                                          # real firmware and the Pi's side together - an evening of 72 bars up to SALVA VIAGGIO
# 0.32.2: the bridge's way out. Stopped by the banco on the Pi it never ended (python-rtmidi closes an input holding the
# interpreter and waits for the port's thread, which waits for the interpreter): the lock-up itself in forty lines of C,
# the closings that do not lock up, the real program told to stop with ports that never finish closing
step "way out" tail 1 python3 tests/sagga_wayout_tests.py
step "plugins" tail 1 python3 tests/sagga_plugin_tests.py    # (RMH=<a RaspiMIDIHub checkout>: in the hub's own plugin host too)
step "m8 link" tail 1 python3 tools/m8link/test_link.py
step "hub" tail 1 python3 tests/sagga_hub_tests.py
step "hwtest" tail 1 python3 tests/sagga_hwtest_tests.py
step "sgqmid" tail 1 python3 tests/sagga_sgqmid_tests.py
step "slicer" tail 1 python3 tests/sagga_slicer_tests.py               # 0.13 a break into slices (the hub page)
step "editor" tail 1 python3 tests/sagga_editor_tests.py               # 0.14 the projects' web editor (converter, hub, bridge, page)
step "zynthian" tail 1 python3 tests/sagga_zyn_tests.py                 # SAGGA SEQ on a Zynthian: the app on Linux, its web panel, the clock's time
step "pagine" tail 1 python3 tests/sagga_pagine_tests.py                # ... and SAGGA's tablet pages there, without RaspiMIDIHub
step "ableton" tail 1 python3 tests/sagga_ableton_tests.py             # 0.32.3 DA ABLETON: the clips -> a project of steps, played by the firmware
# the live effects of the set: FIGO on norns (a fake norns, softcut modelled), SCENA on the Ksoloti Gills
if command -v texlua >/dev/null 2>&1; then step "figo" tail 1 texlua tools/norns/test_figo.lua; else echo "figo: skipped (no texlua)"; fi
c++ -std=c++11 -O2 tools/gills/test_scena.cpp -o build/test_scena
step "scena" tail 1 build/test_scena
python3 tools/gills/make_scena.py build/scena.axp >/dev/null
for f in scena scena_aux; do
    if cmp -s build/$f.axp tools/gills/$f.axp; then echo "$f.axp: made from the engine, up to date"; else echo "$f.axp: FAIL, run python3 tools/gills/make_scena.py"; exit 1; fi
done
if [ -n "$KSOLOTI" ]; then sh tools/gills/armcheck/check_arm.sh; else echo "scena arm: skipped (KSOLOTI= a ksoloti checkout)"; fi
# 0.32.5: VARIAZIONI on the Gills (FIGO and SCENA in one object), alone and beside Microcosm or Chroma for a bus
# (the effect patches in tools/gills/effetti/, the merged ones next to figo_scena.axp)
c++ -std=c++14 -O2 -Itools/gills tools/gills/test_variazioni.cpp -o build/test_variazioni
step "variazioni" tail 1 build/test_variazioni
mkdir -p build/bus
python3 tools/gills/make_bus.py --out build/bus --cpp >/dev/null
for f in figo_scena figo_scena_aux microcosm_figo_scena chroma_console_figo_scena; do
    if cmp -s build/bus/$f.axp tools/gills/$f.axp; then echo "$f.axp: made from the engines, up to date"; else echo "$f.axp: FAIL, run python3 tools/gills/make_bus.py"; exit 1; fi
done
for e in microcosm:MICROCOSM chroma_console:CHROMA; do
    b=${e%%:*}; d=${e##*:}
    c++ -std=c++14 -O2 -w -DHOST_TEST -DEFFECT="\"$PWD/build/bus/${b}_effect.cpp\"" -DMERGED="\"$PWD/build/bus/${b}_figo_scena.cpp\"" -D$d tools/gills/test_bus.cpp -o build/test_bus_$b
    step "bus $b" tail 1 build/test_bus_$b
done
if [ -n "$KSOLOTI" ]; then step "bus arm" tail 14 python3 tools/gills/armcheck/check_bus.py; else echo "bus arm: skipped (KSOLOTI= a ksoloti checkout)"; fi
if python3 -c "import numpy, scipy" 2>/dev/null && command -v ffmpeg >/dev/null; then step "strati" tail 1 python3 tests/strati_tests.py; else echo "strati: skipped (needs numpy, scipy, ffmpeg)"; fi
if [ -n "$SANITIZE" ]; then export SAGGA_SIM_CFLAGS="-fsanitize=address,undefined -fno-sanitize-recover=undefined -g"; fi
step "sim" tail 1 python3 tests/sagga_sim_tests.py
# 0.21: the fuzz with ASan + UBSan whenever this compiler has them (200 runs of it found a line of the screen written
# past its buffer: nothing a run without them can see)
# 0.33: and the same random hands on the project a new one is on the FM-1 - the set (every track its role, 32 steps):
# HOST_STD, tests/host.c. The first row starts from the blank project of 0.32, as the tests written before 0.33 do
if [ -z "$SAGGA_SIM_CFLAGS" ] && echo 'int main(void){return 0;}' | cc -fsanitize=address,undefined -x c - -o build/san_probe 2>/dev/null && build/san_probe; then
    step "fuzz" tail 3 env SAGGA_SIM_CFLAGS="-fsanitize=address,undefined -fno-sanitize-recover=undefined -g" python3 tests/sagga_fuzz.py "${FUZZ:-24}"
    step "fuzz set" tail 3 env HOST_STD=1 SAGGA_SIM_CFLAGS="-fsanitize=address,undefined -fno-sanitize-recover=undefined -g" python3 tests/sagga_fuzz.py "${FUZZ:-24}"
else
    step "fuzz" tail 3 python3 tests/sagga_fuzz.py "${FUZZ:-24}"
    step "fuzz set" tail 3 env HOST_STD=1 python3 tests/sagga_fuzz.py "${FUZZ:-24}"
fi
step "explore" head 12 python3 tests/sagga_explore.py --veloce          # 0.11 the explorer: every gesture, the rules (tutto: senza --veloce)
step "explore hw" head 8 python3 tests/sagga_explore.py --hw-prova      # 0.11 the explorer on the FM-1, with the simulator in its place
step "hw explore" tail 1 python3 tests/sagga_hw_explore_tests.py        # 0.11 the Windows runner, against a fake FM-1
step "banco prova" head 12 python3 tests/sagga_explore.py --banco-prova # 0.20.3 the banco (FM-1, Pi, grid), with the simulator as the FM-1
step "banco" tail 1 python3 tests/sagga_banco_tests.py                  # 0.20.3 the banco's runner on the Pi, a fake FM-1 and RaspiMIDIHub
step "celle" tail 1 python3 tests/sagga_celle_tests.py                  # 0.20.9 the keeper of the FM-1's cells (RaspiMIDIHub loses them)
# 0.46.2: the rows of the sheet of the hand tests as written sessions - each a posto with the simulator as the FM-1 (the
# banco's with the Pi's own runner, its regista, the pilot and the garden, in front of the simulator played live) and
# NOT a posto without its gesture (SAGGA_FOGLIO_LUNGO=1: the garden's rows without their gestures too, ten minutes more)
step "foglio" tail 1 python3 tests/sagga_foglio_tests.py
if [ -n "$FAILED" ]; then echo "SAGGA TESTS: FAILED:$FAILED"; exit 1; fi
echo "SAGGA TESTS: all passed"
