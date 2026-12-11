#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# SAGGA SEQ on a Zynthian (docs/SAGGA-ZYNTHIAN.md). On the Zynthian, as root (ssh root@zynthian.local), from the unpacked
# sagga-zynthian folder:
#     sh install.sh             builds sagga-zyn, installs it with its panel and the grid's bridge, starts them at boot
#     sh install.sh --remove    stops them and takes the services away (the projects stay in /zynthian/sagga)
# Run it again after an update: the projects (/zynthian/sagga/state, /zynthian/sagga/projects) are kept.
set -e
[ "$(id -u)" = 0 ] || { echo "va eseguito come root (ssh root@zynthian.local)"; exit 1; }
HERE=$(cd "$(dirname "$0")" && pwd)
if [ -d "$HERE/firmware" ]; then ROOT=$HERE; else ROOT=$(cd "$HERE/../.." && pwd); fi
DEST=/zynthian/sagga
UNITS=/etc/systemd/system

if [ "$1" = "--remove" ]; then
    systemctl disable --now sagga-grid-bridge.service sagga-zyn.service 2>/dev/null || true
    rm -f $UNITS/sagga-zyn.service $UNITS/sagga-grid-bridge.service
    systemctl daemon-reload
    echo "tolto. I progetti restano in $DEST/state e $DEST/projects; per cancellare tutto: rm -r $DEST"
    exit 0
fi

need=""
command -v cc >/dev/null 2>&1 || need="$need gcc libc6-dev"
[ -f /usr/include/alsa/asoundlib.h ] || need="$need libasound2-dev"
python3 -c "import mido, rtmidi" 2>/dev/null || need="$need python3-mido python3-rtmidi"
if [ -n "$need" ]; then
    echo "installo:$need"
    apt-get update >/dev/null 2>&1 || true
    apt-get install -y --no-install-recommends $need || { echo "apt non ce l'ha fatta: lo Zynthian è su internet?"; exit 1; }
fi

sh "$ROOT/tools/zynthian/build.sh" "$ROOT/build/zynthian/sagga-zyn"

systemctl stop sagga-grid-bridge.service sagga-zyn.service 2>/dev/null || true
install -d $DEST $DEST/hub $DEST/state $DEST/projects
install -m 755 "$ROOT/build/zynthian/sagga-zyn" $DEST/
install -m 644 "$ROOT/tools/zynthian/pannello.html" $DEST/
install -m 755 "$ROOT/tools/sagga_grid_bridge.py" $DEST/
install -m 644 "$ROOT/tools/hub/sagga_patterns.py" "$ROOT/tools/hub/sagga_progs.py" $DEST/hub/
rm -rf $DEST/hub/patterns $DEST/hub/progressions
cp -r "$ROOT/tools/hub/patterns" "$ROOT/tools/hub/progressions" $DEST/hub/
install -m 644 "$ROOT/tools/zynthian/sagga-zyn.service" $UNITS/sagga-zyn.service
install -m 644 "$ROOT/tools/zynthian/sagga-grid-bridge-zyn.service" $UNITS/sagga-grid-bridge.service
systemctl daemon-reload
systemctl enable sagga-zyn.service sagga-grid-bridge.service

cat <<EOF

Fatto. Ora RIAVVIA lo Zynthian (reboot): SAGGA SEQ deve partire prima di JACK per tenersi i Launchpad.
Dopo il riavvio:
  - il pannello: http://zynthian.local:8091/ sul tablet (o http://<ip dello Zynthian>:8091/)
  - nello Zynthian, tra i dispositivi MIDI: attiva "SAGGA SEQ 1" in modo multitimbrico (docs/SAGGA-ZYNTHIAN.md)
  - se qualcosa non va: journalctl -u sagga-zyn -e   e   journalctl -u sagga-grid-bridge -e
EOF
