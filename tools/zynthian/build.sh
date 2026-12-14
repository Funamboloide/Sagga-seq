#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# SAGGA SEQ on a Zynthian (docs/SAGGA-ZYNTHIAN.md): builds sagga-zyn, the FM-1's app for Linux, from the sources beside
# this script (the repository, or the unpacked sagga-zynthian zip). On the Zynthian: gcc and libasound2-dev are there.
#     sh tools/zynthian/build.sh [OUT]          (default: build/zynthian/sagga-zyn)
set -e
cd "$(dirname "$0")/../.."
OUT=${1:-build/zynthian/sagga-zyn}
mkdir -p "$(dirname "$OUT")"
VER=$(sed -n 's/^#define SQ_VERSION "\(.*\)"/\1/p' firmware/src/dinghy.c)
if [ ! -f /usr/include/alsa/asoundlib.h ]; then
    echo "mancano gli header di ALSA: apt install libasound2-dev"; exit 1
fi
echo "compilo SAGGA SEQ $VER per questo computer (un minuto su un Pi)..."
cc -O2 -Wall -Wno-unused-function -DDINGHY_HOST -DSAGGA_ZYN -DAPP_VER="\"$VER\"" -Ifirmware/src -Ifirmware/gen \
    -c firmware/src/dinghy.c -o "$OUT-app.o"
cc -O2 -Wall -c tools/zynthian/zyn_io.c -o "$OUT-io.o"
cc -o "$OUT" "$OUT-app.o" "$OUT-io.o" -lasound -lpthread
rm -f "$OUT-app.o" "$OUT-io.o"
echo "fatto: $OUT"
