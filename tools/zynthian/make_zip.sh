#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# The Zynthian's package of SAGGA SEQ (docs/SAGGA-ZYNTHIAN.md): what install.sh builds and installs on the Zynthian.
#     sh tools/zynthian/make_zip.sh X.Y.Z [OUT_DIR]       -> OUT_DIR/sagga-zynthian-X.Y.Z.zip (default build/release)
# (tools/make_release.sh makes it with the release's other files)
set -e
VER=${1:?version, e.g. 0.38.1}
cd "$(dirname "$0")/../.."
OUT=${2:-build/release}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
Z="sagga-zynthian-$VER"
D="$T/$Z"
mkdir -p "$D/firmware/src" "$D/firmware/gen" "$D/tools/zynthian" "$D/tools/hub" "$D/tools/raspimidihub"
cp firmware/src/*.c firmware/src/*.h "$D/firmware/src/"
cp firmware/gen/*.h "$D/firmware/gen/"
cp tools/zynthian/*.c tools/zynthian/*.h tools/zynthian/*.sh tools/zynthian/*.py tools/zynthian/*.service tools/zynthian/*.html "$D/tools/zynthian/"
for p in sagga_remote sagga_live sagga_motori sagga_mod sagga_mutes sagga_bsp; do   # (SAGGA's pages: sagga_pagine.py; 0.47: no sagga_break)
    mkdir -p "$D/tools/raspimidihub/$p"
    cp "tools/raspimidihub/$p/__init__.py" "$D/tools/raspimidihub/$p/"
done
cp tools/sagga_grid_bridge.py tools/sagga_pilota.py tools/sagga_giardino.py tools/patches.example.json "$D/tools/"
(cd tools && tar cf - $(find giardino -name "*.py" -not -path "*/__pycache__/*")) | tar xf - -C "$D/tools"   # the garden's mind (0.43: HUMUS's engine; 0.44: its own)
cp tools/hub/sagga_patterns.py tools/hub/sagga_progs.py "$D/tools/hub/"
(cd tools/hub && tar --exclude=__pycache__ -cf - patterns progressions) | (cd "$D/tools/hub" && tar xf -)
cp docs/SAGGA-ZYNTHIAN.md "$D/LEGGIMI.md"                     # (the guide, at the top of the folder)
cp LICENSE "$D/"
cp tools/zynthian/install.sh "$D/install.sh"
(cd "$T" && rm -f "$OUT/$Z.zip" && zip -qr "$OUT/$Z.zip" "$Z")
echo "$OUT/$Z.zip"
