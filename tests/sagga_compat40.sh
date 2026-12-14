#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# 0.41: a 0.40.0 firmware opens a project saved by 0.41 (what its patterns were loaded as, and those that wait to be heard -
# chunk 9 - skipped: the rest as it was, the patterns' genres too), and 0.41 one saved by 0.40.0 - and a project that
# says none of it is saved by both byte for byte (tests/sagga_compat40.c).
# 0.40.0's core is taken from git as it was released (commit f093972); without that history here (a shallow clone,
# GitHub's build): skipped.
set -e
cd "$(dirname "$0")/.."
REF=f093972
if ! git cat-file -e "$REF^{commit}" 2>/dev/null; then echo "compat 0.40.0: skipped (0.40.0 is not in the git history here)"; exit 0; fi
D=build/compat40
rm -rf "$D"; mkdir -p "$D/src40" "$D/img"
for f in sagga_seq_core.c sagga_seq_core.h sagga_img27.h sagga_beats.c sagga_beats.h sagga_beats_data.h sagga_setgenre_data.h sagga_devices.h; do
    git show "$REF:firmware/src/$f" > "$D/src40/$f"
done
cc -std=c11 -O1 -w -Ifirmware/src tests/sagga_compat40.c firmware/src/sagga_seq_core.c firmware/src/sagga_beats.c -o "$D/now"
cc -std=c11 -O1 -w -I"$D/src40" -DOLD40 tests/sagga_compat40.c "$D/src40/sagga_seq_core.c" "$D/src40/sagga_beats.c" -o "$D/old"
"$D/now" write "$D/img"
"$D/old" relay "$D/img"
"$D/now" check "$D/img"
