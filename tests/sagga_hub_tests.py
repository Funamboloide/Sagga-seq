#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA HUB tests: the USB-MIDI packetizer and SLIP (both ways, against the C header too), the PC link over a
pseudo-terminal with fake cards, the firmware library web page with a fake installer. No Pi, no hardware.

    python3 tests/sagga_hub_tests.py            (from the repository root)
"""
import json
import os
import pty
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HUB = os.path.join(ROOT, 'tools', 'hub')                   # in the repository (tests/ next to tools/)
if not os.path.isdir(HUB):
    HUB = os.path.join(HERE, 'hub')                        # in the unpacked zip
RP2040 = os.path.join(HUB, 'rp2040')
if not os.path.isdir(RP2040):
    RP2040 = os.path.join(HERE, 'rp2040')
sys.path.insert(0, HUB)
import usbmidi_pkt as U                                    # noqa: E402
import sagga_pc_host as PC                                 # noqa: E402
import sagga_fw as FW                                      # noqa: E402

FAILS = []
CHECKS = [0]


def check(cond, what):
    CHECKS[0] += 1
    if not cond:
        FAILS.append(what)
        print('  FAIL:', what)


def t_packets():
    print('packets: MIDI bytes <-> USB-MIDI packets, running status, SysEx, realtime inside a SysEx')
    p = U.Packetizer(1)
    out = p.feed(bytes([0x90, 60, 100, 0x80, 60, 0]))
    check(out == [bytes([0x19, 0x90, 60, 100]), bytes([0x18, 0x80, 60, 0])], 'note on / off on cable 1 (%s)' % out)
    out = p.feed(bytes([0x90, 60, 100, 64, 90, 67, 0]))             # running status
    check([U.unpack(x)[1] for x in out] == [bytes([0x90, 60, 100]), bytes([0x90, 64, 90]), bytes([0x90, 67, 0])], 'running status expands')
    out = p.feed(bytes([0xC0, 5, 0xD0, 7, 0xE0, 0, 64]))
    check([x[0] & 15 for x in out] == [0xC, 0xD, 0xE] and U.unpack(out[0])[1] == bytes([0xC0, 5]), 'two-byte and three-byte channel messages')
    out = p.feed(bytes([0xF0, 1, 2, 3, 4, 5, 0xF7]))                 # 7 bytes: 4, 4, 5
    check([x[0] & 15 for x in out] == [0x4, 0x4, 0x5] and out[-1][1] == 0xF7, 'SysEx of 7 bytes: two CIN 4 and a CIN 5 (%s)' % out)
    out = p.feed(bytes([0xF0, 1, 0xF7]))
    check([x[0] & 15 for x in out] == [0x7], 'SysEx of 3 bytes: one CIN 7')
    out = p.feed(bytes([0xF0, 1, 2, 0xF7]))
    check([x[0] & 15 for x in out] == [0x4, 0x5], 'SysEx of 4 bytes: CIN 4 then 5')
    out = p.feed(bytes([0xF0, 1, 2, 3, 0xF7]))
    check([x[0] & 15 for x in out] == [0x4, 0x6], 'SysEx of 5 bytes: CIN 4 then 6')
    out = p.feed(bytes([0xF0, 1, 0xF8, 2, 0xF7]))
    check([x[0] & 15 for x in out] == [0xF, 0x4, 0x5] and out[0][1] == 0xF8 and out[1][1:4] == bytes([0xF0, 1, 2]) and out[2][1] == 0xF7,
          'a clock inside a SysEx goes out at once, the SysEx stays whole (%s)' % out)
    out = p.feed(bytes([0xF8, 0xFA, 0xFC]))
    check([x[1] for x in out] == [0xF8, 0xFA, 0xFC] and all(x[0] == 0x1F for x in out), 'realtime: CIN F')
    out = p.feed(bytes([0xF1, 3, 0xF2, 1, 2, 0xF6]))
    check([x[0] & 15 for x in out] == [0x2, 0x3, 0x5], 'system common: F1 (2), F2 (3), F6 (1)')
    out = p.feed(bytes([0xF0, 1, 2, 0x90, 60, 1]))                   # a status cuts the SysEx short
    check([x[0] & 15 for x in out] == [0x4, 0x5, 0x9] and out[1][1] == 0xF7, 'a SysEx cut by a note: ended with an F7, then the note (%s)' % out)
    check(U.unpack(bytes([0x19, 0x90, 60, 100])) == (1, bytes([0x90, 60, 100])) and U.unpack(bytes([0x10, 1, 2, 3])) is None, 'unpack, and CIN 0 is not a packet')
    # SLIP
    f = U.slip_encode(bytes([0x04, 0xF0, 0xC0, 0xDB]))
    check(f == bytes([0xC0, 0x04, 0xF0, 0xDB, 0xDC, 0xDB, 0xDD, 0xC0]), 'SLIP escapes END and ESC (%s)' % f.hex())
    d = U.SlipDecoder()
    got = d.feed(f[:3]) + d.feed(f[3:]) + d.feed(bytes([1, 2, 3, 4, 5, 6, 0xC0])) + d.feed(U.slip_encode(bytes([0x19, 0x90, 1, 2])))
    check(got == [bytes([0x04, 0xF0, 0xC0, 0xDB]), bytes([0x19, 0x90, 1, 2])], 'SLIP decodes across reads, drops a long frame (%s)' % got)


def t_c_header():
    print('the C header slip_midi.h agrees with the Python (host test, and bytes compared)')
    src = os.path.join(RP2040, 'test_slip_midi.c')
    exe = os.path.join(tempfile.gettempdir(), 'sagga_slip_test_%d' % os.getpid())
    r = subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', src, '-o', exe], capture_output=True, text=True)
    check(r.returncode == 0, 'test_slip_midi.c compiles (%s)' % r.stderr[-300:])
    if r.returncode == 0:
        r = subprocess.run([exe], capture_output=True, text=True)
        check(r.returncode == 0 and 'ok' in r.stdout, 'the C test passes (%s)' % r.stdout.strip())
        os.remove(exe)
    # the same frame from both sides
    c = r'''#include <stdio.h>
#include "slip_midi.h"
int main(void){uint8_t o[10];const uint8_t p[4]={0x04,0xF0,0xC0,0xDB};size_t n=slip_encode_pkt(p,o);for(size_t i=0;i<n;i++)printf("%02x",o[i]);printf("\n");return 0;}'''
    cs = os.path.join(tempfile.gettempdir(), 'sagga_slip_cmp_%d.c' % os.getpid())
    open(cs, 'w').write(c)
    r = subprocess.run(['cc', '-std=c11', '-I', RP2040, cs, '-o', exe], capture_output=True, text=True)
    if r.returncode == 0:
        out = subprocess.run([exe], capture_output=True, text=True).stdout.strip()
        check(out == U.slip_encode(bytes([0x04, 0xF0, 0xC0, 0xDB])).hex(), 'C and Python encode the same bytes (%s)' % out)
        os.remove(exe)
    os.remove(cs)


def t_pc_link():
    print('the PC link: packets from the "RP2040" reach the right card, bytes from a card go out as frames')
    import tty
    m, s = pty.openpty()                                   # the UART: we are the RP2040 on m, the link on s
    tty.setraw(s)                                          # (bytes as they are: no line discipline, no EOT)
    tty.setraw(m)
    r1, w1 = os.pipe()                                     # card 1: the link writes w1 (we read r1); it reads c1r
    c1r, c1w = os.pipe()
    r2, w2 = os.pipe()
    c2r, c2w = os.pipe()
    # a "card" fd must be read and written on the same fd: give the link a socketpair instead
    import socket
    a1, b1 = socket.socketpair()
    a2, b2 = socket.socketpair()
    for x in (a1, b1, a2, b2):
        x.setblocking(False)
    os.set_blocking(s, False)
    link = PC.Link(s, [b1.fileno(), b2.fileno()])
    done = threading.Event()
    th = threading.Thread(target=link.pump, args=(done,), daemon=True)
    th.start()
    # RP2040 -> Pi: a note on cable 0, a CC on cable 1, a SysEx on cable 0
    frames = U.slip_encode(bytes([0x09, 0x90, 60, 100])) + U.slip_encode(bytes([0x1B, 0xB0, 7, 99]))
    frames += b''.join(U.slip_encode(p) for p in U.Packetizer(0).feed(bytes([0xF0, 1, 2, 3, 4, 0xF7])))
    os.write(m, frames)
    time.sleep(0.4)
    got1 = b''
    got2 = b''
    try:
        got1 = a1.recv(100)
    except BlockingIOError:
        pass
    try:
        got2 = a2.recv(100)
    except BlockingIOError:
        pass
    check(got1 == bytes([0x90, 60, 100, 0xF0, 1, 2, 3, 4, 0xF7]), 'cable 0 -> card 1: the note and the whole SysEx (%s)' % got1.hex())
    check(got2 == bytes([0xB0, 7, 99]), 'cable 1 -> card 2: the CC (%s)' % got2.hex())
    # Pi -> RP2040: bytes written to card 2 come out as frames with cable 1
    a2.send(bytes([0x90, 64, 1, 0xF8]))
    time.sleep(0.4)
    out = os.read(m, 200)
    d = U.SlipDecoder()
    pk = d.feed(out)
    check(pk == [bytes([0x19, 0x90, 64, 1]), bytes([0x1F, 0xF8, 0, 0])], 'card 2 -> cable 1: a note and a clock as packets (%s)' % [x.hex() for x in pk])
    check(link.rx_pkts == 4 and link.bad == 0, 'counters: 4 packets in, none bad (%d, %d)' % (link.rx_pkts, link.bad))
    done.set()
    th.join(1)
    for x in (a1, b1, a2, b2):
        x.close()
    for fd in (m, s, r1, w1, c1r, c1w, r2, w2, c2r, c2w):
        os.close(fd)
    # the card finder
    with tempfile.NamedTemporaryFile('w', suffix='.cards', delete=False) as f:
        f.write(' 0 [vc4hdmi        ]: vc4-hdmi - vc4-hdmi\n 1 [SAGGAM8A       ]: VirMIDI - VirMIDI\n'
                ' 2 [SAGGAPC1       ]: VirMIDI - VirMIDI\n 3 [SAGGAPC2       ]: VirMIDI - VirMIDI\n')
        cards = f.name
    check(PC.virmidi_rawmidi('SAGGAPC2', cards) == '/dev/snd/midiC3D0' and PC.virmidi_rawmidi('SAGGAPC9', cards) is None, 'the virtual cards are found by id')
    os.remove(cards)


def t_fw_page():
    print('the firmware library: list, probe, install through a fake installer, upload, projects')
    d = tempfile.mkdtemp()
    fw, pr = os.path.join(d, 'fw'), os.path.join(d, 'projects')
    os.makedirs(fw)
    os.makedirs(pr)
    open(os.path.join(fw, 'sagga-seq-0.9.fwsc'), 'wb').write(b'x' * 1000)
    open(os.path.join(fw, 'relitto-0.1.fwsc'), 'wb').write(b'y' * 500)
    open(os.path.join(fw, 'notes.txt'), 'w').write('no')
    open(os.path.join(pr, 'sagga-001.sgq'), 'wb').write(b'SGQA' + b'\0' * 20)
    fake = os.path.join(d, 'fake_install.py')
    open(fake, 'w').write('''import sys, time
if "--info" in sys.argv:
    print("FM-1_992  [running]  port: Felucca MIDI 1"); sys.exit(0)
print("package: SAGGA SEQ 0.10 (%s)" % sys.argv[-1]); sys.stdout.flush()
for i in range(3):
    print("\\rwriting %d%%" % (i * 40), end=""); sys.stdout.flush(); time.sleep(0.05)
print("\\ndone: FM-1_992")
sys.exit(0 if "sagga" in sys.argv[-1] else 4)
''')
    FW.INSTALLER = fake
    state = FW.State(fw, pr, writer=FW.BootWriter(fw, mounts=lambda: [('/', ['rw'])]))
    srv = FW.ThreadingHTTPServer(('127.0.0.1', 0), FW.make_handler(state))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % port

    def get(path):
        return urllib.request.urlopen(base + path, timeout=5)
    s = json.loads(get('/api/state').read())
    check([p['name'] for p in s['packages']] == ['relitto-0.1.fwsc', 'sagga-seq-0.9.fwsc'] and s['projects'][0]['name'] == 'sagga-001.sgq',
          'the lists: only .fwsc and .sgq files (%s)' % [p['name'] for p in s['packages']])
    check(s['device'] == ['FM-1_992', 'running', 'Felucca MIDI 1'] and not s['busy'], 'the FM-1 probed through the installer (%s)' % (s['device'],))
    check(b'SAGGA HUB' in get('/').read(), 'the page')
    # 0.22: with the page open the FM-1 is asked who it is when ALSA's clients change, not every 5 s
    clients = [(('20', 'Felucca'), ('129', 'RaspiMIDIHub'))]
    state.alsa_key = lambda: tuple(clients[0])
    state.device_at, state.device_key, n0 = 0, None, state.probes
    for _ in range(4):
        state.device_at -= 6                                          # (6 s later, and again ...)
        json.loads(get('/api/state').read())
    check(state.probes == n0 + 1, 'the page open for half a minute: the installer asked once, not at every look (%d times)' % (state.probes - n0))
    clients[0] = [('24', 'Felucca'), ('129', 'RaspiMIDIHub')]     # the FM-1 restarted: another client
    s2 = json.loads(get('/api/state').read())
    check(state.probes == n0 + 2 and s2['device'] == ['FM-1_992', 'running', 'Felucca MIDI 1'], 'the FM-1 came back as another ALSA client: asked again (%d)' % (state.probes - n0))
    m = FW.IDENT_RE.search('ota-FM-1_973  [update loader (update not finished)]  port: USB-MIDI MIDI 1 52:0\n')
    check(m and m.groups() == ('ota-FM-1_973', 'update loader (update not finished)', 'USB-MIDI MIDI 1 52:0') and FW.IDENT_RE.search('FM-1_973  [running]  port: Felucca MIDI 1').group(2) == 'running',
          '0.23.2: an FM-1 left in its update loader is on the page too (it said: no FM-1) (%s)' % (m and m.groups(),))
    # 0.23.2: asked only when the FM-1 itself has changed - every question makes ALSA clients, and RaspiMIDIHub takes its
    # matrix down and up again at each one that comes or goes
    usb = [(7, (('card1', 501),))]
    state.usb_key = lambda: usb[0]
    json.loads(get('/api/state').read())
    n1 = state.probes                                              # (the FM-1's USB appearance is part of what is watched now: asked once more)
    clients[0] = [('24', 'Felucca'), ('129', 'RaspiMIDIHub'), ('28', 'MicroFreak'), ('130', 'RtMidiIn Client')]
    json.loads(get('/api/state').read())
    check(state.probes == n1, 'a synth plugged in, a program opening a port: the FM-1 is not asked (%d)' % (state.probes - n1))
    state.device_at -= 3600
    json.loads(get('/api/state').read())
    check(state.probes == n1, 'an hour with the page open: not asked again (0.22 asked every ten minutes) (%d)' % (state.probes - n1))
    usb[0] = (7, (('card1', 502),))                                # the kernel made the FM-1's sound card again: same client number, same name
    s3 = json.loads(get('/api/state').read())
    check(state.probes == n1 + 1 and s3['device'][0] == 'FM-1_992', 'the FM-1 made again under the same ALSA number: asked (%d)' % (state.probes - n1))
    clients[0] = [('129', 'RaspiMIDIHub'), ('28', 'MicroFreak')]
    usb[0] = None
    s3 = json.loads(get('/api/state').read())
    check(state.probes == n1 + 1 and s3['device'] is None, 'the FM-1 away: no FM-1 on the page, and nobody asked (%d, %s)' % (state.probes - n1, s3['device']))
    silent = os.path.join(d, 'silent')
    open(silent, 'w').write('1')                                   # an FM-1 that is there and does not answer yet
    code = open(fake).read()
    open(fake, 'w').write(code.replace('if "--info" in sys.argv:', 'import os\nif "--info" in sys.argv and os.path.exists(%r):\n    sys.exit(1)\nif "--info" in sys.argv:' % silent))
    clients[0] = [('24', 'Felucca'), ('129', 'RaspiMIDIHub')]
    usb[0] = (8, (('card1', 600),))
    s3 = json.loads(get('/api/state').read())
    n2 = state.probes
    check(n2 == n1 + 2 and s3['device'] is None, 'the FM-1 back, still starting: asked, no answer (%d)' % (n2 - n1))
    asked = []
    for wait in (3, 4, 10, 11, 30, 31, 600, 3600):                # seconds going by with the page open
        state.device_at -= wait
        json.loads(get('/api/state').read())
        asked.append(state.probes - n2)
    check(asked == [0, 1, 1, 2, 2, 3, 3, 3], 'one that does not answer is asked again after 6, 20 and 60 s, then left alone (%s)' % asked)
    os.unlink(silent)
    usb[0] = (9, (('card1', 700),))
    s3 = json.loads(get('/api/state').read())
    check(state.probes == n2 + 4 and s3['device'][0] == 'FM-1_992', 'it restarts and answers: on the page again (%s)' % (s3['device'],))
    # ... and never because somebody opened the page: a thread of the service asks when the FM-1 comes (watch_fm1)
    state.watched, state.device_key, n3 = True, None, state.probes
    for _ in range(3):
        s3 = json.loads(get('/api/state').read())
    check(state.probes == n3 and s3['device'][0] == 'FM-1_992', 'with the watch on, the page only shows the FM-1 found last: opening it asks nobody (%d)' % (state.probes - n3))
    turns = []

    def nap(sec):
        turns.append(sec)
        if len(turns) == 2:
            usb[0] = (10, (('card1', 800),))                       # the FM-1 restarts while nobody looks at the page
        if len(turns) >= 5:
            raise KeyboardInterrupt
    try:
        FW.watch_fm1(state, sleep=nap)
    except KeyboardInterrupt:
        pass
    check(state.probes == n3 + 2 and turns == [2.0] * 5, 'the watch: a look every 2 s; asked once at its start (nothing known yet) and once when the FM-1 restarted (%d in %d turns)' % (state.probes - n3, len(turns)))
    state.watched = False
    state.alsa_key = lambda: None                                  # (no /proc: the 5 s of before)
    n0 = state.probes - 2
    state.device_at -= 6
    json.loads(get('/api/state').read()); json.loads(get('/api/state').read())
    check(state.probes == n0 + 3, 'where ALSA cannot be read: every 5 s, as before (%d)' % (state.probes - n0))
    # 0.23.2: a POST from a page of another site (its Origin is not this address) is refused, whatever it asks
    def post_from(origin, path='/api/install?file=sagga-seq-0.9.fwsc'):
        req = urllib.request.Request(base + path, data=b'', method='POST', headers={} if origin is None else {'Origin': origin})
        try:
            return urllib.request.urlopen(req, timeout=5).status
        except urllib.error.HTTPError as e:
            return e.code
    check(post_from('http://evil.example') == 403 and post_from('null') == 403 and post_from('http://127.0.0.1:1') == 403 and not state.busy(),
          'a POST from another site (or from a file, or from another port of this machine): 403, nothing installed')
    check(post_from('http://evil.example', '/api/upload') == 403 and post_from('http://evil.example', '/api/project/new?file=x.sgq') == 403,
          '... an upload, a new project: 403 too')
    check(post_from(base, '/api/project/new?file=da-qui.sgq') in (200, 500), 'from the hub\'s own address it is taken (%s)' % post_from(base, '/api/patterns/delete?genre=TECHNO&part=KICK&i=999'))
    req = urllib.request.Request(base + '/api/install?file=sagga-seq-0.9.fwsc', method='POST')
    check(json.loads(urllib.request.urlopen(req, timeout=5).read())['error'] is None, 'install accepted')
    req = urllib.request.Request(base + '/api/install?file=relitto-0.1.fwsc', method='POST')
    try:
        urllib.request.urlopen(req, timeout=5)
        check(False, 'a second install while one runs is refused')
    except urllib.error.HTTPError as e:
        check(e.code == 400 and json.loads(e.read())['error'] == 'an install is running', 'a second install while one runs is refused')
    time.sleep(0.6)
    s = json.loads(get('/api/state').read())
    check(s['result'] == 'ok' and s['job'] == 'sagga-seq-0.9.fwsc' and any('writing 80%' in ln for ln in s['log']) and s['log'][-1] == 'done: ok',
          'the install ran, its progress lines in the log (%s)' % s['log'][-3:])
    req = urllib.request.Request(base + '/api/install?file=relitto-0.1.fwsc', method='POST')
    urllib.request.urlopen(req, timeout=5)
    time.sleep(0.6)
    s = json.loads(get('/api/state').read())
    check(s['result'] == 'failed 4', 'a failing install says so (%s)' % s['result'])
    req = urllib.request.Request(base + '/api/install?file=../etc/passwd', method='POST')
    try:
        urllib.request.urlopen(req, timeout=5)
        check(False, 'a path outside the folder is refused')
    except urllib.error.HTTPError as e:
        check(e.code == 400, 'a path outside the folder is refused')
    body = (b'--B\r\nContent-Disposition: form-data; name="f"; filename="new-0.2.fwsc"\r\nContent-Type: application/octet-stream\r\n\r\n'
            b'\x00\xc0\xff' + b'z' * 300 + b'\r\n--B--\r\n')
    req = urllib.request.Request(base + '/api/upload', data=body, method='POST', headers={'Content-Type': 'multipart/form-data; boundary=B'})

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=5)
    except urllib.error.HTTPError as e:
        check(e.code == 303, 'upload answers with a redirect to the page')
    check(os.path.isfile(os.path.join(fw, 'new-0.2.fwsc')) and os.path.getsize(os.path.join(fw, 'new-0.2.fwsc')) == 303, 'the uploaded package is in the folder, whole')
    check(get('/projects/sagga-001.sgq').read().startswith(b'SGQA'), 'a project downloads')
    try:
        get('/projects/../fw/notes.txt')
        check(False, 'no path escape on downloads')
    except urllib.error.HTTPError as e:
        check(e.code == 404, 'no path escape on downloads')
    # 0.11: the converter: a project downloads as .mid, a .mid uploads as a project of TAPE tracks, a .sgq uploads as it is
    tool = os.path.join(ROOT, 'build', 'sagga_sgqmid')
    srcdir = os.path.join(ROOT, 'tools', 'sgqmid')                               # the repository ...
    inc = os.path.join(ROOT, 'firmware', 'src')
    hwp = os.path.join(ROOT, 'tools', 'hwtest', 'hwtest.sgq')
    if not os.path.isdir(srcdir):                                                 # ... or the unpacked zip
        srcdir = inc = os.path.join(HERE, 'sgqmid')
        tool = os.path.join(d, 'sagga_sgqmid')
        hwp = os.path.join(HERE, 'hub', 'hwtest.sgq')
    if not os.path.isfile(tool):
        subprocess.run(['cc', '-std=c11', '-O2', '-I' + inc, os.path.join(srcdir, 'sagga_sgqmid.c'),
                        os.path.join(inc, 'sagga_seq_core.c'), os.path.join(inc, 'sagga_beats.c'), '-o', tool], check=True)
    FW.SGQMID = tool
    if not os.path.isfile(hwp):
        print('  (no hwtest.sgq here: the converter checks are skipped)')
        srv.shutdown()
        return
    hw = open(hwp, 'rb').read()
    open(os.path.join(pr, 'hw.sgq'), 'wb').write(hw)
    mid = get('/projects/hw.mid').read()
    check(mid[:4] == b'MThd' and len(mid) > 100, 'a project downloads as a MIDI file (%d bytes)' % len(mid))
    body = (b'--B\r\nContent-Disposition: form-data; name="f"; filename="song.mid"\r\nContent-Type: audio/midi\r\n\r\n' + mid + b'\r\n--B--\r\n')
    req = urllib.request.Request(base + '/api/upload', data=body, method='POST', headers={'Content-Type': 'multipart/form-data; boundary=B'})
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=10)
    except urllib.error.HTTPError as e:
        check(e.code == 303, 'a .mid upload answers with the redirect')
    back = os.path.join(pr, 'song.sgq')
    check(os.path.isfile(back) and open(back, 'rb').read()[:4] == b'SGQB', 'the MIDI file became song.sgq in the projects folder')
    body = (b'--B\r\nContent-Disposition: form-data; name="f"; filename="mine.sgq"\r\nContent-Type: application/octet-stream\r\n\r\n' + hw + b'\r\n--B--\r\n')
    req = urllib.request.Request(base + '/api/upload', data=body, method='POST', headers={'Content-Type': 'multipart/form-data; boundary=B'})
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=10)
    except urllib.error.HTTPError as e:
        check(e.code == 303, 'a .sgq upload answers with the redirect')
    check(open(os.path.join(pr, 'mine.sgq'), 'rb').read() == hw, 'the .sgq is in the projects folder, whole')
    # 0.23.2: the piano roll of 0.11 is gone (its Save put a TAPE track on another MIDI channel onto the wrong track,
    # transposed a transposed one again, repeated a short loop): an old link opens the editor's Tape tab, a Save from a
    # page still open is refused and the project is not touched
    try:
        urllib.request.build_opener(NoRedirect).open(base + '/roll/song.sgq', timeout=10); check(False, 'the old piano roll link redirects')
    except urllib.error.HTTPError as e:
        check(e.code == 302 and e.headers.get('Location') == '/edit/song.sgq#tape', 'the old piano roll link opens the editor\'s Tape tab (%s %s)' % (e.code, e.headers.get('Location')))
    try:
        urllib.request.build_opener(NoRedirect).open(base + '/roll/due%20parole.sgq', timeout=10)
    except urllib.error.HTTPError as e:
        check(e.headers.get('Location') == '/edit/due%20parole.sgq#tape', 'a name with a space: quoted in the redirect (%s)' % e.headers.get('Location'))
    check(b'/roll/' not in get('/').read() and b'piano roll' not in get('/').read(), 'the library no longer links the piano roll')
    req = urllib.request.Request(base + '/api/roll?file=hw.sgq', data=b'MThd' + bytes(10), method='POST', headers={'Content-Type': 'audio/midi'})
    try:
        urllib.request.urlopen(req, timeout=10); check(False, 'the old piano roll\'s Save is refused')
    except urllib.error.HTTPError as e:
        check(e.code == 410 and 'Tape' in e.read().decode(), 'the old piano roll\'s Save is refused, and says where it is now (%s)' % e.code)
    check(open(os.path.join(pr, 'hw.sgq'), 'rb').read() == hw and not os.path.isfile(os.path.join(pr, 'hw.sgq.bak')), 'the project is not touched')
    body = (b'--B\r\nContent-Disposition: form-data; name="f"; filename="x.mid"\r\nContent-Type: audio/midi\r\n\r\nnot a midi file\r\n--B--\r\n')
    req = urllib.request.Request(base + '/api/upload', data=body, method='POST', headers={'Content-Type': 'multipart/form-data; boundary=B'})
    try:
        urllib.request.build_opener(NoRedirect).open(req, timeout=10)
        check(False, 'a file that is not MIDI is refused')
    except urllib.error.HTTPError as e:
        check(e.code == 400 and b'non si converte' in e.read(), 'a file that is not MIDI is refused with the reason')
    # the BootWriter on a read-only partition: remount rw, write, remount ro, under the lock
    calls = []
    bw = FW.BootWriter(os.path.join(d, 'boot', 'sagga', 'firmware'), run=lambda cmd: calls.append(cmd),
                       mounts=lambda: [('/', ['rw']), (os.path.join(d, 'boot'), ['ro', 'noatime'])], lock=None)
    os.makedirs(os.path.join(d, 'boot'))
    bw.write(os.path.join(d, 'boot', 'sagga', 'firmware', 'a.fwsc'), b'abc')
    check(calls[0] == ['mount', '-o', 'remount,rw', os.path.join(d, 'boot')] and calls[-1] == ['mount', '-o', 'remount,ro', os.path.join(d, 'boot')]
          and open(os.path.join(d, 'boot', 'sagga', 'firmware', 'a.fwsc'), 'rb').read() == b'abc', 'a read-only boot partition is opened for the write and closed again (%s)' % calls)
    # 0.33: the grid on the page - what the bridge says it is doing, the sides (USB sockets), exchanged and started again
    gstate = os.path.join(d, 'sagga-grid.json')
    os.environ['SAGGA_GRID_STATE'] = gstate
    ran = []
    state.grid_run = lambda cmd: ran.append(cmd)
    g = json.loads(get('/api/state').read())['grid']
    check(g == dict(mode=None, alive=False, since=None, sides=None, pilota=None, giardino=None), 'no bridge, no file: the page says the bridge does not run (%s)' % g)

    def post_grid(what, guard=True):
        req = urllib.request.Request(base + '/api/grid?fai=' + what, data=b'', method='POST', headers={'X-Sagga-Hub': '1'} if guard else {})
        try:
            return urllib.request.urlopen(req, timeout=5).status, b''
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    code, body = post_grid('scambia')
    check(code == 409 and b'prese USB' in body and not ran, 'exchange with no sides known: refused, said why (%s %r)' % (code, body[:40]))
    json.dump(dict(mode='grid', since=1.0, pid=os.getpid(), left='a', right='b'), open(gstate, 'w'))
    open(os.path.join(pr, 'grid_sides.json'), 'w').write('{"left": "1-1.2", "right": "1-1.3"}\n')
    g = json.loads(get('/api/state').read())['grid']
    check(g['alive'] and g['mode'] == 'grid' and g['sides'] == dict(left='1-1.2', right='1-1.3'), 'the bridge runs with the grid: its sides by USB socket (%s)' % g)
    code, body = post_grid('scambia', guard=False)
    check(code == 403 and not ran, 'only the page itself may ask (%s)' % code)
    code, body = post_grid('scambia')
    check(code == 200 and json.load(open(os.path.join(pr, 'grid_sides.json'))) == dict(left='1-1.3', right='1-1.2')
          and ran == [['systemctl', 'restart', 'sagga-grid-bridge']], 'Scambia: the file with the sides exchanged, the bridge started again (%s %s)' % (code, ran))
    code, body = post_grid('riavvia')
    check(code == 200 and len(ran) == 2 and json.load(open(os.path.join(pr, 'grid_sides.json'))) == dict(left='1-1.3', right='1-1.2'),
          'Riavvia: the bridge started again, the sides as they are')
    json.dump(dict(mode='headless', since=1.0, pid=os.getpid()), open(gstate, 'w'))
    check(json.loads(get('/api/state').read())['grid']['mode'] == 'headless', 'a bridge with no Launchpads: said')
    json.dump(dict(mode='grid', since=1.0, pid=2 ** 22 + 12345), open(gstate, 'w'))
    check(not json.loads(get('/api/state').read())['grid']['alive'], 'a state file left by a bridge that is gone: the bridge does not run')

    def boom(cmd):
        raise OSError('no systemctl')
    state.grid_run = boom
    code, body = post_grid('riavvia')
    check(code == 500 and b'non riparte' in body, 'a restart that fails is said (%s)' % code)
    code, body = post_grid('altro')
    check(code == 400, 'anything else: refused')
    page = get('/').read().decode()
    check('IL GRID' in page and "grid('scambia')" in page and "grid('riavvia')" in page and 'id="gst"' in page, 'the page has the grid: its state, the two buttons')
    del os.environ['SAGGA_GRID_STATE']
    # 0.34.2: the tablet's pages wide or tall - the word written with the projects (the pages read it when RaspiMIDIHub
    # starts), RaspiMIDIHub started again
    ran = []
    state.pages_run = lambda cmd: ran.append(cmd)
    pf = os.path.join(pr, 'pagine.txt')
    check(json.loads(get('/api/state').read())['pagine'] == 'larghe' and not os.path.exists(pf), 'no file: the pages are wide')

    def post_pages(word, guard=True):
        req = urllib.request.Request(base + '/api/pagine?come=' + word, data=b'', method='POST', headers={'X-Sagga-Hub': '1'} if guard else {})
        try:
            return urllib.request.urlopen(req, timeout=5).status, b''
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def post_pages_json(word):
        req = urllib.request.Request(base + '/api/pagine?come=' + word, data=b'', method='POST', headers={'X-Sagga-Hub': '1'})
        try:
            r = urllib.request.urlopen(req, timeout=5)
            return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    code, body = post_pages('strette', guard=False)
    check(code == 403 and not ran and not os.path.exists(pf), 'only the page itself may ask (%s)' % code)
    code, body = post_pages_json('larghe')
    check(code == 200 and body == dict(ok=True, pagine='larghe', riparte=False) and not ran and not os.path.exists(pf),
          'Larghe when they are wide: nothing written, RaspiMIDIHub left alone (%s %s)' % (code, body))
    code, body = post_pages_json('strette')
    check(code == 200 and body == dict(ok=True, pagine='strette', riparte=True) and open(pf).read() == 'strette\n'
          and ran == [['systemctl', '--no-block', 'restart', 'raspimidihub']] and json.loads(get('/api/state').read())['pagine'] == 'strette',
          'Strette: the word written with the projects, RaspiMIDIHub started again (its pages are drawn when it starts), the page says tall (%s %s %s)' % (code, body, ran))
    code, body = post_pages_json('strette')
    check(code == 200 and body['riparte'] is False and len(ran) == 1, 'Strette again: nothing to do')
    code, body = post_pages_json('altro')
    check(code == 400 and open(pf).read() == 'strette\n' and len(ran) == 1, 'any other word: refused (%s)' % code)
    for what, patch in (('the banco running', 'banco_running'), ('an install running', 'busy')):
        orig = getattr(state, patch)
        setattr(state, patch, lambda: True)
        code, body = post_pages_json('larghe')
        setattr(state, patch, orig)
        check(code == 409 and open(pf).read() == 'strette\n' and len(ran) == 1, 'with %s the pages stay as they are: RaspiMIDIHub is not started again under it (%s)' % (what, code))
    orig = state.update_status
    state.update_status = lambda: dict(running=True)
    code, body = post_pages_json('larghe')
    state.update_status = orig
    check(code == 409 and len(ran) == 1, "with the Pi's update running: the same (%s)" % code)

    def boom2(cmd):
        raise OSError('no systemctl')
    state.pages_run = boom2
    code, body = post_pages_json('larghe')
    check(code == 500 and b'non riparte' in body and open(pf).read() == 'larghe\n', 'RaspiMIDIHub that does not start again from here: said, the word is written (%s)' % code)
    open(pf, 'w').write(' TALL \n')
    check(json.loads(get('/api/state').read())['pagine'] == 'strette', 'a file written by hand: tall / wide are read too')
    open(pf, 'w').write('boh')
    check(json.loads(get('/api/state').read())['pagine'] == 'larghe', 'any other word in the file: wide, as the pages take it')
    # both ends: the word the page writes is the word the pages read
    sys.path.insert(0, os.path.join(ROOT, 'tests'))
    import sagga_plugin_tests as P
    P.stub_hub()
    state.pages_run = lambda cmd: ran.append(cmd)
    got = []
    for word, want in (('strette', 'tall'), ('larghe', 'wide')):
        post_pages_json(word)
        os.environ['SAGGA_PAGINE'] = pf
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location('sagga_live', os.path.join(ROOT, 'tools', 'raspimidihub', 'sagga_live', '__init__.py'))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            got.append((word, m.PAGES, m.PAGES == want))
        finally:
            del os.environ['SAGGA_PAGINE']
    for k in [k for k in list(sys.modules) if k.startswith('raspimidihub')]:
        del sys.modules[k]
    check(all(g[2] for g in got) and len(got) == 2, "what the Pi's page writes is what a SAGGA page reads: strette -> tall, larghe -> wide (%s)" % got)
    src = open(os.path.join(ROOT, 'tools', 'raspimidihub', 'sagga_live', '__init__.py')).read()
    check('"/boot/firmware/sagga/pagine.txt"' in src and FW.PAGES_FILE == 'pagine.txt' and "--projects /boot/firmware/sagga " in open(os.path.join(HUB, 'sagga-fw.service')).read(),
          "the pages look for the word where the Pi's page writes it: pagine.txt in /boot/firmware/sagga, the service's projects folder")
    page = get('/').read().decode()
    check('LE PAGINE DEL TABLET' in page and "pagine('larghe')" in page and "pagine('strette')" in page and 'id="pst"' in page and 'RaspiMIDIHub riparte' in page,
          'the page has the tablet\'s pages: which they are, the two buttons, and that RaspiMIDIHub starts again')
    # 0.42: the pilot on or off - the word written with the projects (the bridge reads it when it starts), the bridge
    # started again; what the pilot does comes with the bridge's state
    ran = []
    state.grid_run = lambda cmd: ran.append(cmd)
    lf = os.path.join(pr, 'pilota.txt')
    check(json.loads(get('/api/state').read())['pilota'] is False and not os.path.exists(lf), 'no file: the pilot is off')

    def post_pilot(word, guard=True):
        req = urllib.request.Request(base + '/api/pilota?come=' + word, data=b'', method='POST', headers={'X-Sagga-Hub': '1'} if guard else {})
        try:
            r = urllib.request.urlopen(req, timeout=5)
            return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    code, body = post_pilot('acceso', guard=False)
    check(code == 403 and not ran and not os.path.exists(lf), 'only the page itself may ask (%s)' % code)
    code, body = post_pilot('spento')
    check(code == 200 and body == dict(ok=True, pilota='spento', riparte=False) and not ran and not os.path.exists(lf),
          'Spento when it is off: nothing written, the bridge left alone (%s %s)' % (code, body))
    code, body = post_pilot('acceso')
    check(code == 200 and body == dict(ok=True, pilota='acceso', riparte=True) and open(lf).read() == 'acceso\n'
          and ran == [['systemctl', 'restart', 'sagga-grid-bridge']] and json.loads(get('/api/state').read())['pilota'] is True,
          'Acceso: the word written with the projects, the grid\'s bridge started again, the page says on (%s %s %s)' % (code, body, ran))
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import sagga_grid_bridge as GB
    check(GB.pilot_wanted(pr) and GB.PILOT_FILE == FW.PILOT_FILE and set(GB.PILOT_ON) == set(FW.PILOT_ON),
          'what the page writes is what the bridge reads: pilota.txt, acceso')
    code, body = post_pilot('acceso')
    check(code == 200 and body['riparte'] is False and len(ran) == 1, 'Acceso again: nothing to do')
    code, body = post_pilot('boh')
    check(code == 400 and len(ran) == 1, 'any other word: refused (%s)' % code)
    orig = state.banco_running
    state.banco_running = lambda: True
    code, body = post_pilot('spento')
    state.banco_running = orig
    check(code == 409 and open(lf).read() == 'acceso\n' and len(ran) == 1, 'with the banco running: the pilot stays as it is (%s)' % code)
    state.grid_run = boom
    code, body = post_pilot('spento')
    check(code == 500 and 'riavvia il grid' in body.decode() and open(lf).read() == 'spento\n',
          'a bridge that does not start again: said, the word is written (%s %r)' % (code, body[:80]))
    check(not GB.pilot_wanted(pr), '... and the bridge will read it as off')
    os.environ['SAGGA_GRID_STATE'] = gstate
    pil = dict(on=True, armed=False, minutes=20, section='DROP', coming='BREAK', phrase=4, phrases=40, playing=True)
    json.dump(dict(mode='grid', since=1.0, pid=os.getpid(), pilota=pil), open(gstate, 'w'))
    g = json.loads(get('/api/state').read())['grid']
    check(g['pilota'] == pil, "the bridge's state: what the pilot does reaches the page (%s)" % g.get('pilota'))
    json.dump(dict(mode='grid', since=1.0, pid=2 ** 22 + 12345, pilota=pil), open(gstate, 'w'))
    check(json.loads(get('/api/state').read())['grid']['pilota'] is None, '... not from a bridge that is gone')
    del os.environ['SAGGA_GRID_STATE']
    page = get('/').read().decode()
    check('IL PILOTA' in page and "pilota('acceso')" in page and "pilota('spento')" in page and 'id="ilst"' in page and 'AUTO' in page,
          'the page has the pilot: what it does, the two buttons, where it is steered (the AUTO view)')
    # 0.43: the garden - on or off as the pilot, what it does from the bridge's state, what the page asks it in a file
    # of the bridge's control folder
    ran = []
    state.grid_run = lambda cmd: ran.append(cmd)
    gf = os.path.join(pr, 'giardino.txt')
    check(json.loads(get('/api/state').read())['giardino'] is False and not os.path.exists(gf), 'no file: the garden is off')

    def post_g(path, body=None, guard=True):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else b'', method='POST',
                                     headers=dict({'X-Sagga-Hub': '1'} if guard else {}, **({'Content-Type': 'application/json'} if body is not None else {})))
        try:
            r = urllib.request.urlopen(req, timeout=5)
            return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    code, body = post_g('/api/giardino?come=acceso', guard=False)
    check(code == 403 and not ran, 'the garden: only the page itself may ask (%s)' % code)
    code, body = post_g('/api/giardino?come=acceso')
    check(code == 200 and body == dict(ok=True, giardino='acceso', riparte=True) and open(gf).read() == 'acceso\n'
          and ran == [['systemctl', 'restart', 'sagga-grid-bridge']] and json.loads(get('/api/state').read())['giardino'] is True,
          'Acceso: the word with the projects, the bridge started again (%s %s %s)' % (code, body, ran))
    import sagga_giardino as SG
    MIND = SG._mind()                                        # (0.45: the garden's mind, for its settings)
    check(GB.garden_wanted(pr) and GB.GARDEN_FILE == FW.GARDEN_FILE and SG.CMD_FILE == FW.GARDEN_CMD,
          'what the page writes is what the bridge and the garden read')
    code, body = post_g('/api/giardino?come=acceso')
    check(code == 200 and body['riparte'] is False and len(ran) == 1, 'Acceso again: nothing to do')
    ctl = tempfile.mkdtemp()
    os.environ['SAGGA_CONTROL'] = ctl
    os.environ['SAGGA_GRID_STATE'] = gstate
    code, body = post_g('/api/giardino/cmd', {'cmd': 'raccogli', 'traccia': 9})
    check(code == 409 and not os.listdir(ctl), 'no bridge with a garden: nothing asked (%s)' % code)
    gd = dict(on=True, playing=True, rules=[12, 13], finita=False, old_fm1=False, ricicla=False, set=dict(since=1700000000.0),
              tracks=[dict(t=5, role='basso', slot=2, age=1, life=5, gen=2, how='3 variazioni', parents=['T6 basso'])],
              humus=dict(count=40, kept=2, old=0, origins={'finito': 30, 'raccolto': 2},
                         newest=[dict(id='71b96b0e81', name='T9 accordi', origin='raccolto', kept=True, deaths=1, gen=0, old=False, hits=4, length=32)]))
    json.dump(dict(mode='grid', since=1.0, pid=os.getpid(), giardino=gd), open(gstate, 'w'))
    check(json.loads(get('/api/state').read())['grid']['giardino'] == gd, "the bridge's state: what the garden does reaches the page")
    code, body = post_g('/api/giardino/cmd', {'cmd': 'raccogli', 'traccia': 9})
    f = os.path.join(ctl, 'giardino-cmd.json')
    check(code == 200 and json.load(open(f)) == {'cmd': 'raccogli', 'traccia': 9}, 'RACCOGLI T9: asked in the control folder (%s)' % code)
    for bad in ({'cmd': 'raccogli', 'traccia': 13}, {'cmd': 'raccogli', 'traccia': True}, {'cmd': 'boh'}, {'cmd': 'proteggi', 'seme': 5},
                {'cmd': 'terra_nuova'}, {'cmd': 'ricicla'}, {'cmd': 'ricicla', 'on': 1}, [1, 2]):
        code, body = post_g('/api/giardino/cmd', bad)
        check(code == 400, 'a request the garden does not know: refused (%r: %s)' % (bad, code))
    code, body = post_g('/api/giardino/cmd', {'cmd': 'set_nuovo'}, guard=False)
    check(code == 403, 'the commands too: only the page itself')
    code, body = post_g('/api/giardino/cmd', {'cmd': 'set_nuovo'})
    check(code == 200 and json.load(open(f)) == {'cmd': 'set_nuovo'}, '0.44 SET NUOVO asked')
    # 0.44 RICICLA: asked of the garden that runs, and kept with the projects for the next start - what else giardino.json says stays
    sf = os.path.join(pr, 'giardino.json')
    json.dump({'acqua': 0.8}, open(sf, 'w'))
    code, body = post_g('/api/giardino/cmd', {'cmd': 'ricicla', 'on': True})
    check(code == 200 and json.load(open(f)) == {'cmd': 'ricicla', 'on': True} and json.load(open(sf)) == {'acqua': 0.8, 'ricicla': 1},
          'RICICLA on: asked, and written into giardino.json next to what was there (%s)' % json.load(open(sf)))
    check(SG.SETTINGS_FILE == FW.GARDEN_SETTINGS and SG.read_settings(sf) == ({'acqua': 0.8, 'ricicla': 1}, None),
          '... the file the garden reads its settings from')
    code, body = post_g('/api/giardino/cmd', {'cmd': 'ricicla', 'on': False})
    check(code == 200 and json.load(open(sf)) == {'acqua': 0.8, 'ricicla': 0}, 'RICICLA off: written too')
    # 0.45 THE CLIMATE: the page's sliders - asked of the garden that runs (it takes them at once) and kept with the projects
    code, body = post_g('/api/giardino/cmd', {'cmd': 'clima', 'riposo': 0.3, 'respiro': 1})
    check(code == 200 and json.load(open(f)) == {'cmd': 'clima', 'riposo': 0.3, 'respiro': 1}
          and json.load(open(sf)) == {'acqua': 0.8, 'ricicla': 0, 'riposo': 0.3, 'respiro': 1.0},
          '0.45 CLIMA: two sliders moved - asked, and written into giardino.json next to what was there (%s)' % json.load(open(sf)))
    code, body = post_g('/api/giardino/cmd', {'cmd': 'clima', 'acqua': 0.25, 'vento': 0.6, 'incrocio': 0, 'innesto': 0.5})
    check(code == 200 and json.load(open(sf)) == {'acqua': 0.25, 'vento': 0.6, 'incrocio': 0.0, 'innesto': 0.5, 'ricicla': 0, 'riposo': 0.3, 'respiro': 1.0},
          '... the other four (%s)' % json.load(open(sf)))
    check(set(FW.GARDEN_CLIMATE) == set(MIND.CLIMATE) and all(k in MIND.DEFAULTS for k in FW.GARDEN_CLIMATE)
          and MIND.load_config([json.load(open(sf))])['riposo'] == 0.3,
          "... the same the garden's mind plays, read back by it at its next start")
    # 0.46 THE JOURNEY'S MEMORY: the seventh slider. Settings of 0.44 that said "non riciclare" still mean all of it, until it is moved
    check(MIND.load_config([json.load(open(sf))])['memoria'] == 1.0, '0.46: "ricicla" 0 in giardino.json and no "memoria": all of the journey stays whole')
    code, body = post_g('/api/giardino/cmd', {'cmd': 'clima', 'memoria': 0.25})
    check(code == 200 and json.load(open(f)) == {'cmd': 'clima', 'memoria': 0.25} and json.load(open(sf))['memoria'] == 0.25
          and MIND.load_config([json.load(open(sf))])['memoria'] == 0.25 and 'memoria' in FW.GARDEN_CLIMATE,
          '0.46 MEMORIA: the slider moved - asked, written, read back by the mind (%s)' % json.load(open(sf)))
    for bad in ({'cmd': 'clima'}, {'cmd': 'clima', 'vento': 2}, {'cmd': 'clima', 'acqua': True}, {'cmd': 'clima', 'acqua': 'x'},
                {'cmd': 'clima', 'riposo': -0.1}, {'cmd': 'clima', 'semi': 3}):
        code, body = post_g('/api/giardino/cmd', bad)
        check(code == 400, 'a climate that is none: refused (%r: %s)' % (bad, code))
    check(json.load(open(sf))['riposo'] == 0.3, '... and nothing written')
    os.remove(sf)
    code, body = post_g('/api/giardino/cmd', {'cmd': 'proteggi', 'seme': '71b96b0e81', 'on': False})
    check(code == 200 and json.load(open(f)) == {'cmd': 'proteggi', 'seme': '71b96b0e81', 'on': False}, 'PROTEGGI off asked')
    del os.environ['SAGGA_CONTROL'], os.environ['SAGGA_GRID_STATE']
    page = get('/').read().decode()
    check('IL GIARDINO' in page and "giardino('acceso')" in page and "set_nuovo" in page and 'terra_nuova' not in page and 'id="gdh"' in page
          and 'seconda riga' in page and 'id="gdr"' not in page and "cmd:'ricicla'" not in page and "['memoria','Memoria'," in page,
          'the page has the garden: its voices, the humus, the buttons, where it is steered; '
          '0.46: the RICICLA button is gone - the Memoria slider in its place')
    # 0.47.3: THE TWO BOXES SAY HOW THEY ARE USED, AND NOTHING ELSE (the player: why take up room on the Pi's page). They were 241 and
    # 820 words, with the names of before 0.47 and the version every thing had come with: what the pilot and the garden do, and why,
    # is the manual's
    for box, after, words, said_too in (('IL PILOTA', 'IL GIARDINO', 60, ('prima riga', 'pad 1 ', 'pad 2-7', 'pad 9-13', 'GROOVE, DROP, BREAK, BUILD, OUTRO')),
                                        ('IL GIARDINO', 'LE PAGINE DEL TABLET', 95, ('seconda riga', 'pad 1-12', 'pad 13 AUTO', 'pad 14 MUTATE', 'pad 15 FREEZE', 'pad 16 OUTRO'))):
        b = page.split('<h2>%s</h2>' % box)[1].split('<h2>%s</h2>' % after)[0]
        said = ' '.join(re.sub(r'<[^>]+>', ' ', re.sub(r'<button.*?</button>', '', b)).split()) + ' '
        check(len(said.split()) <= words and all(x in said for x in said_too)
              and not re.search(r'\b0\.\d\d|[Ff]ino alla|ESSENZIALE|PIENO|RESPIRO|AUTOSEMINA|VENTO|GELA\b|Innesto|Riposo|MOSSE|REGIA', said),
              "%s: what it is in a line and the grid's pads, no version and no old name (%d words: %s)" % (box, len(said.split()), said))
    check('REMOTE' not in page.split('<h2>IL PILOTA</h2>')[1].split('<h2>')[0].replace('REMOTE da impostare', ''),
          "0.44: the pilot's words do not ask for the FM-1's REMOTE any more")
    srv.shutdown()


def t_patterns():
    print('0.11: the patterns of the genres: the stock files, a new one kept, the page lists and deletes')
    import sagga_patterns as P
    d = tempfile.mkdtemp()
    stock, mine = os.path.join(d, 'stock'), os.path.join(d, 'projects', 'patterns')
    os.makedirs(stock)
    open(os.path.join(stock, 'TECHNO.txt'), 'w').write('# a comment\nKICK\tX...X...X..xX...\t-\nKICK\tX.x.X...X...X...\t-\n'
                                                       'BASS\t..x-..x.\t..0...7.\nBASS\t..x?\t..0.\nNOPE\tx...\t-\n')
    lib = P.Patterns(mine, stock=stock)
    check(lib.of('TECHNO', 'KICK') == [('X...X...X..xX...', None), ('X.x.X...X...X...', None)] and lib.of('TECHNO', 'BASS') == [('..x-..x.', '..0...7.')],
          'the stock file read: two kicks, one bass (a bad line and an unknown part left out) (%s)' % lib.of('TECHNO', 'BASS'))
    check(lib.summary()['TECHNO'] == {'KICK': 2, 'BASS': 1} and lib.summary()['HOUSE'] == {}, 'the counts (%s)' % lib.summary()['TECHNO'])
    k = lib.add('TECHNO', 'KICK', 'X...X.x.X...X...', None)
    check(k == 2 and os.path.isfile(os.path.join(mine, 'TECHNO.txt')) and len(lib.of('TECHNO', 'KICK')) == 3 and len(lib.of('TECHNO', 'BASS')) == 1,
          'a new kick kept: the genre\'s file starts from the stock one (%d)' % k)
    check(open(os.path.join(stock, 'TECHNO.txt')).read().count('KICK') == 2, 'the stock file is not touched')
    for bad in (('KICK', 'X..y', None), ('BASS', 'x...', None), ('BASS', 'x...', 'z...'), ('PROG', 'x...', None), ('KICK', '....', None), ('KICK', '-x..', None)):
        try:
            lib.add('TECHNO', *bad); check(False, 'refused: %s' % (bad,))
        except ValueError:
            check(True, '')
    check(lib.delete('TECHNO', 'KICK', 0) and lib.of('TECHNO', 'KICK')[0][0] == 'X.x.X...X...X...' and not lib.delete('TECHNO', 'KICK', 9), 'a pattern deleted, by its number')
    # 0.29: the patterns you kept in AMAPIANO (a genre that left) go to REGGAETON, each under its part or its family's
    os.makedirs(os.path.join(stock, 'retired'))
    open(os.path.join(stock, 'retired', 'AMAPIANO.txt'), 'w').write('# 0.28\nKICK\tX...X...X...X...\t-\nPIANO\tx..x....\tn..n....\n')
    open(os.path.join(stock, 'REGGAETON.txt'), 'w').write('# reggaeton\nKICK\tX...X...X...X...\t-\nSNARE\t...X..x....X..x.\t-\nCHORD\tx.......\tm.......\n')
    open(os.path.join(mine, 'AMAPIANO.txt'), 'w').write('# 0.28 and mine\nKICK\tX...X...X...X...\t-\nPIANO\tx..x....\tn..n....\n'
                                                        'KICK\tX..x....X.......\t-\nCLAP\t....x..x\t-\nPIANO\t..x...x.\t..N...N.\nCOWBELL\tx.x.x.x.\t-\n')
    n = lib.retire()
    rg = lib.lines('REGGAETON')
    check(n == 3 and lib.of('REGGAETON', 'KICK') == [('X...X...X...X...', None), ('X..x....X.......', None)] and lib.of('REGGAETON', 'SNARE')[1] == ('....x..x', None)
          and lib.of('REGGAETON', 'CHORD')[1] == ('..x...x.', '..N...N.') and any(ln.startswith('# 0.29') for ln in rg),
          '0.29: yours of AMAPIANO into REGGAETON - the kick, the clap as a SNARE, the piano as a CHORD; 0.28\'s own and a part of no family it has stay (%d %s)' % (n, rg[-4:]))
    check(lib.retire() == 0 and len(lib.lines('REGGAETON')) == len(rg) and os.path.isfile(os.path.join(mine, 'AMAPIANO.txt')), '... once; the old file left as it was')
    # 0.34: the stock became phrases of two bars. A genre's file of yours holds the stock of its day: those lines give way to
    # the new stock, yours follow it in their order; a genre you never touched has no file of yours and is the stock's
    os.makedirs(os.path.join(stock, P.BEFORE_034))
    open(os.path.join(stock, P.BEFORE_034, 'HOUSE.txt'), 'w').write('# 0.33\nKICK\tX...X...X...X..x\t-\nBASS\t..x...x...x...x.\t..0...0...0...7.\n')
    open(os.path.join(stock, 'HOUSE.txt'), 'w').write('# house, 0.34\nKICK\tX...X...X...X...X...X...X...X..x\t-\nBASS\t..x...x...x...x...x...x...x..x.x\t..0...0...0...7...0...0...0..5.7\n')
    open(os.path.join(mine, 'HOUSE.txt'), 'w').write('# 0.33 and mine\nKICK\tX...X...X...X..x\t-\nBASS\t..x...x...x...x.\t..0...0...0...7.\n'
                                                     'KICK\tX..x..x.X.......\t-\nBASS\tx-------x---x---\t0.......3...5...\n')
    n = lib.restock()
    hs = lib.lines('HOUSE')
    check(n >= 1 and lib.of('HOUSE', 'KICK') == [('X...X...X...X...X...X...X...X..x', None), ('X..x..x.X.......', None)]
          and lib.of('HOUSE', 'BASS') == [('..x...x...x...x...x...x...x..x.x', '..0...0...0...7...0...0...0..5.7'), ('x-------x---x---', '0.......3...5...')]
          and any(ln.startswith('# 0.34') for ln in hs),
          '0.34: a genre\'s file of yours - the stock of 0.33 in it gives way to the phrases of two bars, the patterns you kept follow them (%d, %s)' % (n, hs[-3:]))
    check(lib.restock() == 0 and lib.lines('HOUSE') == hs, '... once')
    check(not os.path.isfile(os.path.join(mine, 'JUNGLE.txt')), '... a genre with no file of yours gets none: it reads the stock')
    rg2 = lib.lines('REGGAETON')
    check(any(ln.startswith('# 0.29') for ln in rg2) and lib.of('REGGAETON', 'KICK')[-1] == ('X..x....X.......', None) and lib.retire() == 0,
          '... and what 0.29 moved into a genre is still there, with its note: nothing is moved twice (%s)' % rg2[-5:])
    # ... and with the files the hub is installed with: a file of yours started from the stock of 0.33, or from the one of
    # 0.14 .. 0.28 where it was another, plus one pattern of yours - after it, the stock of 0.34 and that one pattern
    real = os.path.join(HERE, '..', 'tools', 'hub', 'patterns')
    bad = []
    for era in (0, 1):
        m2 = os.path.join(d, 'mine%d' % era)
        os.makedirs(m2)
        for g in P.GENRES:
            if not os.path.isfile(os.path.join(real, P.BEFORE_034, '%s.txt' % g)):
                continue                                    # (0.38: DUB and HYPERPOP are new - no file of yours began from the stock of 0.33)
            src = open(os.path.join(real, P.BEFORE_034, '%s.txt' % g)).read().split('# (the stock of the versions before')
            if era and len(src) < 2:
                continue
            body = src[era] if not era else '# older\n' + src[1].split('\n', 1)[1]
            open(os.path.join(m2, '%s.txt' % g), 'w').write(body + 'KICK\tX..x..x.X.....x.\t-\n')
        l2 = P.Patterns(m2, stock=real)
        l2.restock()
        for g in P.GENRES:
            if not os.path.isfile(os.path.join(m2, '%s.txt' % g)):
                continue
            want = [(q, t, n) for _, q, t, n in P.parse(l2.stock_lines(g))] + [('KICK', 'X..x..x.X.....x.', None)]   # (0.37.2: the vocabulary first)
            got = [(q, t, n) for _, q, t, n in l2.entries(g)]
            if got != want or sum(ln == P.VOCAB_END for ln in l2.lines(g)) != (1 if l2.vocab(g) else 0):
                bad.append((era, g, len(got), len(want)))
    check(not bad, '0.34: every genre\'s file as the hub ships it - the stock of 0.33 (and of 0.14 .. 0.28 in the six genres where it was another) all gives way, your one pattern is the only one kept (%s)' % bad[:4])
    # 0.38: DUB and HYPERPOP are new genres: a file of yours in them begins from the stock of 0.38, and the restock of 0.34
    # (at every start) leaves it as it is - the stock, then your pattern
    m3 = os.path.join(d, 'mine038')
    os.makedirs(m3)
    l3 = P.Patterns(m3, stock=real)
    for g in ('DUB', 'HYPERPOP'):
        l3.add(g, 'KICK', 'X..x..x.X.....x.', '-')
    was = {g: [(q, t, n) for _, q, t, n in l3.entries(g)] for g in ('DUB', 'HYPERPOP')}
    l3.restock()
    check(all(len(was[g]) > 20 and was[g][-1] == ('KICK', 'X..x..x.X.....x.', None) and [(q, t, n) for _, q, t, n in l3.entries(g)] == was[g]
              for g in ('DUB', 'HYPERPOP')) and not os.path.isfile(os.path.join(real, P.BEFORE_034, 'DUB.txt')),
          '0.38: a file of yours in DUB or HYPERPOP (new genres: no stock before 0.34) keeps the stock and your pattern, in their order, through the restock (%s)'
          % {g: len(was[g]) for g in was})
    # 0.38: EXPERIMENTAL and ELECTRO left the library: a file of yours in them (their stock of 0.34 .. 0.37, or of before,
    # and one pattern of yours) - your pattern goes to FOOTWORK and to TECHNO, the stock stays behind; once
    m4 = os.path.join(d, 'mine038r')
    os.makedirs(m4)
    for era, old in enumerate(('EXPERIMENTAL', 'ELECTRO')):
        src = open(os.path.join(real, 'retired', '%s.txt' % old)).read().split('# (0.38:')
        body = src[0] if not era else '# older\n' + src[1].split('\n', 1)[1]
        open(os.path.join(m4, '%s.txt' % old), 'w').write(body + 'KICK\tX..x..x.X.....x.\t-\nBASS\tx-------x---x---\t0.......3...5...\n')
    l4 = P.Patterns(m4, stock=real)
    n4 = l4.retire()
    fw4, tc4 = l4.lines('FOOTWORK'), l4.lines('TECHNO')
    check(n4 == 4 and l4.of('FOOTWORK', 'KICK')[-1] == ('X..x..x.X.....x.', None) and l4.of('TECHNO', 'KICK')[-1] == ('X..x..x.X.....x.', None)
          and l4.of('FOOTWORK', 'SUB')[-1:] == [('x-------x---x---', '0.......3...5...')] and l4.of('TECHNO', 'BASS')[-1:] == [('x-------x---x---', '0.......3...5...')]
          and any(ln.startswith('# 0.29') and 'EXPERIMENTAL' in ln for ln in fw4) and any(ln.startswith('# 0.29') and 'ELECTRO' in ln for ln in tc4)
          and l4.retire() == 0 and len(l4.lines('FOOTWORK')) == len(fw4),
          '0.38: yours of EXPERIMENTAL into FOOTWORK (the bass as its SUB), of ELECTRO into TECHNO - only yours: their stock (0.34 .. 0.37, or older) stays behind; once (%d %s)'
          % (n4, fw4[-3:]))
    # the page
    fw, pr = os.path.join(d, 'fw'), os.path.join(d, 'projects')
    os.makedirs(fw)
    P.STOCK = stock
    state = FW.State(fw, pr, writer=FW.BootWriter(fw, mounts=lambda: [('/', ['rw'])]), pat_writer=FW.BootWriter(mine, mounts=lambda: [('/', ['rw'])]))
    state.patterns.stock = stock
    srv = FW.ThreadingHTTPServer(('127.0.0.1', 0), FW.make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % srv.server_address[1]
    j = json.loads(urllib.request.urlopen(base + '/api/patterns?genre=techno', timeout=5).read())
    check(j['genre'] == 'TECHNO' and len(j['genres']) == 22 and [p['part'] for p in j['parts']] == ['KICK', 'BASS'] and len(j['parts'][0]['list']) == 3,
          'GET /api/patterns: the genre part by part - the stock\'s two kicks (0.34: the one deleted above came back with the stock made new) and '
          'the one kept (%s)' % [(p['part'], len(p['list'])) for p in j['parts']])
    req = urllib.request.Request(base + '/api/patterns/delete?genre=TECHNO&part=BASS&i=0', method='POST')
    check(json.loads(urllib.request.urlopen(req, timeout=5).read())['ok'] and not lib.of('TECHNO', 'BASS'), 'POST delete: the bass is gone')
    check(b'PATTERN SUL PI' in urllib.request.urlopen(base + '/', timeout=5).read(), 'the page has the patterns')
    srv.shutdown()


def fm1_library():
    """the FM-1's library: {genre: {part: its variations}}, read from the firmware's table (the comment of each part)"""
    import re
    src = None
    for p in (os.path.join(ROOT, 'firmware', 'src', 'sagga_beats_data.h'), os.path.join(HERE, 'sgqmid', 'sagga_beats_data.h')):
        if os.path.isfile(p):
            src = open(p).read()
            break
    out = {}
    for func, n, note, main, first, genre, part in re.findall(
            r"\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\},\s*/\*\s*([A-Z0-9+ ]+?)\s+([A-Z0-9 ]+?)\s*\*/", src or ''):
        out.setdefault(genre.strip(), {})[part.strip()] = int(n)
    return out


def t_vocabolario():
    print('0.37.2: the live\'s vocabulary - first in a genre\'s patterns, in the stock and in a file of yours, once')
    import sagga_patterns as P
    real = os.path.join(HUB, 'patterns')
    vdir = os.path.join(real, P.VOCAB)
    lib = fm1_library()
    check(len(lib) == 22 and lib['DUBTECHNO']['BASS'] == 12 and lib['JUNGLE']['ARP'] == 6, 'the FM-1\'s library read from the firmware (%d genres)' % len(lib))
    # the vocabulary as the hub ships it: every pattern two bars of a part the FM-1 has in that genre - BEAT and COOK reach
    # the Pi's patterns of a part only past the FM-1's own -, its number on the FM-1 the one its comment says, none the stock's
    files = sorted(f[:-4] for f in os.listdir(vdir) if f.endswith('.txt'))
    check(files == ['BALANI', 'DNB', 'DUBTECHNO', 'FOOTWORK', 'JUNGLE', 'MERENGUE', 'REGGAETON'] and set(files) <= set(P.GENRES),
          'seven genres have a vocabulary (%s)' % files)
    bad, total, nums = [], 0, {}
    for g in files:
        lines = open(os.path.join(vdir, '%s.txt' % g), encoding='utf-8').read().splitlines()
        seen, stock = {}, {(p, t, n) for _, p, t, n in P.Patterns(real, stock=None).entries(g)}
        for i, p, t, n in P.parse(lines):
            seen[p] = seen.get(p, 0) + 1
            num = lib.get(g, {}).get(p, 0) + seen[p]
            nums['%s %s' % (g, p)] = nums.get('%s %s' % (g, p), ()) + (num,)
            if p not in lib.get(g, {}) or len(t) != 32 or (p, t, n) in stock or not lines[i - 1].startswith('# %s #%d: ' % (p, num)):
                bad.append((g, p, t, lines[i - 1]))
            total += 1
        if any(not ln.startswith('#') and not P.parse([ln]) for ln in lines if ln.strip()):
            bad.append((g, 'a line that is no pattern'))
    check(not bad and total == 50, 'every one of the 50: two bars, a part the FM-1 has in its genre, its number in its comment, not the stock\'s (%s)' % bad[:3])
    check(nums['DUBTECHNO BASS'] == (13, 14, 15, 16, 17, 18) and nums['DUBTECHNO CHORD'][0] == 13 and nums['REGGAETON CONGA'][0] == 13
          and nums['MERENGUE HAT'][0] == 13 and nums['MERENGUE PERC'][0] == 13 and nums['BALANI PERC'] == (13, 14, 15)
          and nums['JUNGLE ARP'] == (7, 8, 9, 10, 11, 12) and nums['DNB LEAD'] == (7, 8, 9), 'the numbers the live\'s sheet gives (%s)' % sorted(nums.items())[:3])
    # the stock: the vocabulary first, then the genre's file as gen_beats.py writes it; a genre with none is its file
    d = tempfile.mkdtemp()
    empty = os.path.join(d, 'nobody')
    lp = P.Patterns(empty, stock=real)
    bad = []
    for g in P.GENRES:
        gen = P.Patterns(real, stock=None)
        voc = P.parse(lp.vocab(g))
        for part in P.PARTS:
            v = [(t, n) for _, p, t, n in voc if p == part]
            if lp.of(g, part) != v + gen.of(g, part):
                bad.append((g, part))
        if not voc and lp.lines(g) != open(os.path.join(real, '%s.txt' % g), encoding='utf-8').read().splitlines():
            bad.append((g, 'lines'))
    check(not bad, 'the stock read: the vocabulary first, the generated patterns after it, as they were; the genres with none as they were (%s)' % bad[:4])
    hdr = lp.lines('DUBTECHNO')
    check(hdr[0].startswith('# SAGGA SEQ 0.11 pattern library, DUBTECHNO') and hdr[2].startswith('# SAGGA SEQ 0.37.2') and hdr.count(P.VOCAB_END) == 1,
          '... after the file\'s header, closed by its mark (%s)' % hdr[:3])
    # a file of yours as 0.34 .. 0.37.1 left it (the stock of its day, the 0.34 mark, a pattern of yours): the vocabulary goes
    # in before every pattern, yours after the stock as before; once
    mine = os.path.join(d, 'mine')
    os.makedirs(mine)
    gen = P.Patterns(real, stock=None)
    open(os.path.join(mine, 'DUBTECHNO.txt'), 'w').write('\n'.join(gen.lines('DUBTECHNO') + [P.RESTOCK_MARK, 'BASS\tx---x---x---x---\t0...3...5...7...']) + '\n')
    open(os.path.join(mine, 'TECHNO.txt'), 'w').write('\n'.join(gen.lines('TECHNO') + [P.RESTOCK_MARK, 'KICK\tX..xX...X..xX...\t-']) + '\n')
    techno = open(os.path.join(mine, 'TECHNO.txt')).read()
    open(os.path.join(mine, 'DNB.txt'), 'wb').write(b'# not utf-8 \xff\xfe\nLEAD\tx...\t0...\n')
    lm = P.Patterns(mine, stock=real)
    n = lm.vocabolario()
    voc = [(t, nn) for _, p, t, nn in P.parse(lm.vocab('DUBTECHNO')) if p == 'BASS']
    got = lm.of('DUBTECHNO', 'BASS')
    check(n == 1 and got[:6] == voc and got[6:-1] == gen.of('DUBTECHNO', 'BASS') and got[-1] == ('x---x---x---x---', '0...3...5...7...')
          and lm.lines('DUBTECHNO').count(P.VOCAB_END) == 1 and lm.lines('DUBTECHNO')[0].startswith('# SAGGA SEQ 0.11'),
          'a file of yours: the vocabulary first (BASS #13-#18 on the FM-1), the stock, then yours (#31 now: it was #25) (%d, %d)' % (n, len(got)))
    check(open(os.path.join(mine, 'TECHNO.txt')).read() == techno and open(os.path.join(mine, 'DNB.txt'), 'rb').read().startswith(b'# not utf-8 \xff'),
          '... a genre with no vocabulary is left as it is, and so is a file that cannot be read')
    after = lm.lines('DUBTECHNO')
    check(lm.vocabolario() == 0 and lm.restock() == 0 and lm.lines('DUBTECHNO') == after, '... once; the 0.34 restock leaves it as it is')
    # the page deletes one of the vocabulary from a file of yours: it stays deleted
    check(lm.delete('DUBTECHNO', 'BASS', 0) and lm.of('DUBTECHNO', 'BASS')[0] == voc[1] and lm.vocabolario() == 0, '... one of it deleted stays deleted')
    # a file started now (a pattern kept from the FM-1): it is the stock with the vocabulary and yours; nothing goes in twice
    k = lm.add('MERENGUE', 'HAT', 'x.x.x.x.x.x.x.x.x.x.x.x.x.x.xxxx', None)
    mh = [(t, nn) for _, p, t, nn in P.parse(lm.vocab('MERENGUE')) if p == 'HAT']
    check(k == len(mh) + len(gen.of('MERENGUE', 'HAT')) and lm.of('MERENGUE', 'HAT')[:len(mh)] == mh and lm.vocabolario() == 0
          and lm.lines('MERENGUE').count(P.VOCAB_END) == 1, 'a genre\'s file started from the stock has the vocabulary first, once (the kept one is #%d)' % (k + 13))
    m1 = lm.lines('MERENGUE')
    lm.restock()
    check([(p, t, nn) for _, p, t, nn in lm.entries('MERENGUE')] == [(p, t, nn) for _, p, t, nn in P.parse(m1)] and lm.lines('MERENGUE').count(P.VOCAB_END) == 1,
          '... and the 0.34 restock, made on it, keeps the same patterns in the same order')
    # a file of yours from before 0.34 (the stock of 0.33 and a kick): at the start the hub restocks it, then the vocabulary
    old = open(os.path.join(real, P.BEFORE_034, 'FOOTWORK.txt'), encoding='utf-8').read().split('# (the stock of the versions before')[0]
    open(os.path.join(mine, 'FOOTWORK.txt'), 'w').write(old + 'KICK\tX..x..x.X.....x.\t-\n')
    lm.restock()
    lm.vocabolario()
    fk = lm.of('FOOTWORK', 'KICK')
    vk = [(t, nn) for _, p, t, nn in P.parse(lm.vocab('FOOTWORK')) if p == 'KICK']
    check(fk[:4] == vk and fk[4:-1] == gen.of('FOOTWORK', 'KICK') and fk[-1] == ('X..x..x.X.....x.', None) and lm.lines('FOOTWORK').count(P.VOCAB_END) == 1,
          '... a file from before 0.34: the phrases of two bars with the vocabulary first, your kick after (%d)' % len(fk))
    # the hub page's start puts it in (State: retire, restock, the vocabulary)
    check(lm.restock() == 0 and open(os.path.join(mine, 'DNB.txt'), 'rb').read().startswith(b'# not utf-8 \xff'), '... the restock too leaves a file it cannot read as it is')
    fw, pr = os.path.join(d, 'fw'), os.path.join(d, 'projects')
    os.makedirs(os.path.join(pr, 'patterns'))
    open(os.path.join(pr, 'patterns', 'JUNGLE.txt'), 'w').write('\n'.join(gen.lines('JUNGLE') + [P.RESTOCK_MARK, 'ARP\txxxx\t0c7c']) + '\n')
    state = FW.State(fw, pr, writer=FW.BootWriter(fw, mounts=lambda: [('/', ['rw'])]),
                     pat_writer=FW.BootWriter(os.path.join(pr, 'patterns'), mounts=lambda: [('/', ['rw'])]))
    jl, ja = state.patterns.lines('JUNGLE'), state.patterns.of('JUNGLE', 'ARP')
    check(os.path.samefile(state.patterns.stock, real) and jl.count(P.VOCAB_END) == 1 and ja[-1] == ('xxxx', '0c7c')
          and ja[:6] == [(t, nn) for _, p, t, nn in P.parse(state.patterns.vocab('JUNGLE')) if p == 'ARP'],
          'the hub, starting, puts the vocabulary into a genre file of yours, yours after it (%d lines)' % len(jl))
    tools = os.path.join(ROOT, 'tools')
    check('patterns/vocabolario' in open(os.path.join(tools, 'make_release.sh')).read() and 'patterns/vocabolario' in open(os.path.join(HUB, 'install_hub.sh')).read(),
          'the zip carries the vocabulary and the Pi installs it')


def t_progressions():
    print('0.11: the progressions of the genres: the words, the stock files, one kept, by likeness; the page lists, adds and deletes')
    import sagga_progs as Q
    d = tempfile.mkdtemp()
    stock, mine = os.path.join(d, 'stock'), os.path.join(d, 'projects', 'progressions')
    os.makedirs(stock)
    open(os.path.join(stock, 'HOUSE.txt'), 'w').write('# house\nSATISFYING\tii7 V7 Imaj7\nDREAMY\tImaj7 IVmaj7\tthe deep one\n'
                                                      'EPIC\ti bVI bVII i\n-\tI IV\nCALM\tI\nDREAMY\tImaj7 Xmaj7\n')
    lib = Q.Progressions(mine, stock=stock)
    check([(m, Q.name(r)) for m, r, _ in lib.of('HOUSE')] == [('SATISFYING', 'ii7 V7 Imaj7'), ('DREAMY', 'Imaj7 IVmaj7'), ('EPIC', 'i bVI bVII i'), ('ANY', 'I IV')],
          'the stock file read (an unknown mood, a chord that is none: left out) (%s)' % [Q.name(r) for _, r, _ in lib.of('HOUSE')])
    check(lib.of('HOUSE', 'DREAMY')[0][2] == 'the deep one' and lib.summary()['HOUSE'] == {'SATISFYING': 1, 'DREAMY': 1, 'EPIC': 1, 'ANY': 1}, 'its name, the counts')
    ref = [(s, sh) for s, sh, _, _ in Q.parse('Imaj7 IV')]
    check([Q.name(r) for _, r, _ in lib.ordered('HOUSE', 'ANY', ref)][:2] == ['Imaj7 IVmaj7', 'I IV'], 'by likeness to Imaj7 IV (%s)' % [Q.name(r) for _, r, _ in lib.ordered('HOUSE', 'ANY', ref)])
    check(Q.distance(ref, Q.parse('Imaj7 IV')) == 0 and Q.distance([(0, 10), (8, 9)], Q.parse('bVI i')) < Q.distance([(0, 10), (8, 9)], Q.parse('ii V')),
          'the same: 0; turned round: nearer than another')
    k = lib.add('HOUSE', 'DREAMY', Q.parse('IVmaj9:8 Imaj9:8^1'))
    check(k == 1 and os.path.isfile(os.path.join(mine, 'HOUSE.txt')) and 'DREAMY\tIVmaj9:8 Imaj9:8^1' in open(os.path.join(mine, 'HOUSE.txt')).read(),
          'a new one kept: the 2nd DREAMY, the file started from the stock one (%d)' % k)
    for bad in (('HOUSE', 'CALM', [(0, 9, 0, 0)]), ('NOPE', 'ANY', [(0, 9, 0, 0)]), ('HOUSE', 'ANY', []), ('HOUSE', 'ANY', [(12, 9, 0, 0)]), ('HOUSE', 'ANY', [(0, 99, 0, 0)])):
        try:
            lib.add(*bad); check(False, 'refused: %s' % (bad,))
        except ValueError:
            check(True, '')
    for bad in ('', 'X', 'i:99', 'Iwhat', 'i ' * 9):
        try:
            Q.parse(bad); check(False, 'not a progression: %r' % bad)
        except ValueError:
            check(True, '')
    # 0.29: the progressions you kept in GRIME go to DUBSTEP (0.28's own stay behind)
    os.makedirs(os.path.join(stock, 'retired'))
    open(os.path.join(stock, 'retired', 'GRIME.txt'), 'w').write('# 0.28\nDARK\ti bII\n')
    open(os.path.join(mine, 'GRIME.txt'), 'w').write('# 0.28 and mine\nDARK\ti bII\nTENSE\ti bV i\tmine\n')
    n = lib.retire()
    check(n == 1 and [(m, Q.name(r), nm) for m, r, nm in lib.of('DUBSTEP')] == [('TENSE', 'i #IV i', 'mine')] and lib.retire() == 0,
          '0.29: yours of GRIME into DUBSTEP, once (%d %s)' % (n, lib.of('DUBSTEP')))
    # the page
    fw, pr = os.path.join(d, 'fw'), os.path.join(d, 'projects')
    os.makedirs(fw)
    state = FW.State(fw, pr, writer=FW.BootWriter(fw, mounts=lambda: [('/', ['rw'])]), pat_writer=FW.BootWriter(mine, mounts=lambda: [('/', ['rw'])]))
    state.progs.stock = stock
    srv = FW.ThreadingHTTPServer(('127.0.0.1', 0), FW.make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % srv.server_address[1]
    j = json.loads(urllib.request.urlopen(base + '/api/progressions?genre=house', timeout=5).read())
    check(j['genre'] == 'HOUSE' and len(j['genres']) == 22 and j['moods'][0] == 'ANY' and len(j['list']) == 5 and j['list'][4]['chords'] == 'IVmaj9:8 Imaj9:8^1',
          'GET /api/progressions: the genre\'s, with their moods (%s)' % [x['chords'] for x in j['list']])
    req = urllib.request.Request(base + '/api/progressions/add?genre=HOUSE&mood=EPIC&chords=' + urllib.parse.quote('i bVI bIII bVII'), method='POST')
    check(json.loads(urllib.request.urlopen(req, timeout=5).read())['i'] == 1 and len(lib.of('HOUSE', 'EPIC')) == 2, 'POST add: written on the page, the 2nd EPIC')
    req = urllib.request.Request(base + '/api/progressions/add?genre=HOUSE&mood=EPIC&chords=nope', method='POST')
    try:
        urllib.request.urlopen(req, timeout=5); check(False, 'a bad one refused')
    except urllib.error.HTTPError as e:
        check(e.code == 400, 'POST add: not a progression: 400')
    req = urllib.request.Request(base + '/api/progressions/delete?genre=HOUSE&i=0', method='POST')
    check(json.loads(urllib.request.urlopen(req, timeout=5).read())['ok'] and not lib.of('HOUSE', 'SATISFYING'), 'POST delete: the first is gone')
    check(b'PROGRESSIONI SUL PI' in urllib.request.urlopen(base + '/', timeout=5).read(), 'the page has the progressions')
    srv.shutdown()


def hub_zip(top='sagga-hub-9.9', script=None, page=None, drop=(), extra=None, link=None):
    """0.20.1: a sagga-hub zip as make_release.sh makes it (only the files the update looks at)"""
    import io, zipfile
    files = {'install_hub.sh': script or '#!/bin/sh\necho "fake install $*"\necho "sagga_sgqmid built"\n',
             'hub/sagga_fw.py': page or 'ROUTES = (\'/api/update\',)\n', 'hub/sagga-fw.service': '[Unit]\n',
             'fm1_install.py': '', 'sagga_grid_bridge.py': ''}
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for k, v in files.items():
            if k not in drop:
                z.writestr(top + '/' + k, v)
        for k, v in (extra or {}).items():
            z.writestr(k, v)
        if link:
            zi = zipfile.ZipInfo(top + '/' + link)
            zi.external_attr = 0o120777 << 16
            z.writestr(zi, '/etc/passwd')
    return b.getvalue()


def t_update_delete():
    print('0.20.1: a package away; the Pi updates itself from a sagga-hub zip (checked, a unit of its own, the log after)')
    d = tempfile.mkdtemp()
    fw, pr, up = os.path.join(d, 'fw'), os.path.join(d, 'projects'), os.path.join(d, 'run', 'sagga-update')
    os.makedirs(fw)
    os.makedirs(pr)
    open(os.path.join(fw, 'sagga-0.19.fwsc'), 'wb').write(b'x' * 100)
    open(os.path.join(fw, 'sagga-0.20.fwsc'), 'wb').write(b'y' * 100)
    open(os.path.join(fw, 'notes.txt'), 'w').write('no')
    fake = os.path.join(d, 'fake_install.py')
    open(fake, 'w').write('import sys, time\nif "--info" in sys.argv:\n    print("FM-1_970  [running]  port: Felucca MIDI 1"); sys.exit(0)\n'
                          'time.sleep(0.8)\nprint("done")\n')
    FW.INSTALLER = fake
    FW.SYSTEMD_RUN = None
    FW.pc_enabled = lambda: False
    state = FW.State(fw, pr, writer=FW.BootWriter(fw, mounts=lambda: [('/', ['rw'])]), upd_dir=up)
    srv = FW.ThreadingHTTPServer(('127.0.0.1', 0), FW.make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % srv.server_address[1]

    def post(path, data=None, guard=True, ctype=None):
        h = {FW.GUARD: '1'} if guard else {}
        if ctype:
            h['Content-Type'] = ctype
        req = urllib.request.Request(base + path, data=data, method='POST', headers=h)
        try:
            r = urllib.request.urlopen(req, timeout=10)
            return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def upload(zb, name='sagga-hub-9.9.zip', guard=True):
        body = (b'--B\r\nContent-Disposition: form-data; name="f"; filename="' + name.encode() + b'"\r\n'
                b'Content-Type: application/zip\r\n\r\n' + zb + b'\r\n--B--\r\n')
        return post('/api/update', body, guard, 'multipart/form-data; boundary=B')

    def wait_done(t=8.0):
        end = time.time() + t
        while time.time() < end:
            st = state.update_status()
            if st and not st['running']:
                return st
            time.sleep(0.05)
        return state.update_status()

    def state_json():
        return json.loads(urllib.request.urlopen(base + '/api/state', timeout=5).read())

    page = urllib.request.urlopen(base + '/', timeout=5).read()
    check(b'AGGIORNA IL PI' in page and b'pkdel(' in page and b"'X-Sagga-Hub':'1'" in page and b'data-n=' in page,
          'the page: the update section, Elimina, the guard header, names in data- (a quote in a name breaks nothing)')
    check(state_json()['update'] is None, 'no update yet: nothing to show')
    # the delete
    code, _ = post('/api/package/delete?file=sagga-0.19.fwsc', guard=False)
    check(code == 403 and os.path.isfile(os.path.join(fw, 'sagga-0.19.fwsc')), 'a delete without the page header is refused (%d)' % code)
    code, _ = post('/api/package/delete?file=sagga-0.19.fwsc')
    check(code == 200 and not os.path.exists(os.path.join(fw, 'sagga-0.19.fwsc')), 'Elimina: the package is gone (%d)' % code)
    check([p['name'] for p in state_json()['packages']] == ['sagga-0.20.fwsc'], 'the list has one package left')
    for bad in ('sagga-0.19.fwsc', 'notes.txt', '../fw/sagga-0.20.fwsc/../../projects', '../../etc/passwd'):
        code, _ = post('/api/package/delete?file=' + urllib.parse.quote(bad))
        check(code == 404, 'a delete of %s: 404 (%d)' % (bad, code))
    check(os.path.isfile(os.path.join(fw, 'notes.txt')) and os.path.isfile(os.path.join(fw, 'sagga-0.20.fwsc')), 'nothing else went away')
    req = urllib.request.Request(base + '/api/install?file=sagga-0.20.fwsc', method='POST')
    urllib.request.urlopen(req, timeout=5)
    code, body = post('/api/package/delete?file=sagga-0.20.fwsc')
    check(code == 409 and os.path.isfile(os.path.join(fw, 'sagga-0.20.fwsc')), 'the package being installed is not deleted (%d %s)' % (code, body))
    code, body = upload(hub_zip())
    check(code == 409 and b'FM-1' in body, 'no update while the FM-1 installs: the restart would kill the install (%d %s)' % (code, body))
    time.sleep(1.2)
    # the zips that are refused, and why
    for zb, why, what in ((b'PK not a zip at all', 'non è uno zip', 'not a zip'),
                          (hub_zip(top='sagga-seq-0.20'), 'sagga-hub-X', 'the source zip, not the hub'),
                          (hub_zip(extra={'other/x': 'y'}), 'una cartella sola', 'two folders'),
                          (hub_zip(extra={'sagga-hub-9.9/../../evil': 'y'}), 'fuori dalla cartella', 'a path out of the folder'),
                          (hub_zip(extra={'/etc/cron.d/x': 'y'}), 'fuori dalla cartella', 'an absolute path'),
                          (hub_zip(link='hub/patterns'), 'symlink', 'a link'),
                          (hub_zip(drop=('install_hub.sh',)), 'manca install_hub.sh', 'no installer'),
                          (hub_zip(drop=('hub/sagga_fw.py',)), 'manca hub/sagga_fw.py', 'no page'),
                          (hub_zip(script='echo hi\n'), "non è lo script", 'an installer that is not ours'),
                          (hub_zip(page='def broken(:\n'), 'non è Python valido', 'a page that does not compile'),
                          (hub_zip(page='print(1)\n'), 'non sa aggiornarsi', 'an older hub (0.20): its page has no update')):
        code, body = upload(zb)
        check(code == 400 and why.encode() in body, 'refused, %s: %d %s' % (what, code, body.decode('utf-8', 'replace')))
    rel = os.path.join(ROOT, 'build', 'release020', 'sagga-hub-0.20.zip')
    if os.path.isfile(rel):
        code, body = upload(open(rel, 'rb').read(), name='sagga-hub-0.20.zip')
        check(code == 400 and 'non sa aggiornarsi' in body.decode('utf-8', 'replace'), 'the real 0.20 hub zip is refused: no going back to a page without the update')
    check(not os.path.exists(os.path.join(up, 'update.log')), 'a refused zip starts nothing')
    code, _ = upload(hub_zip(), guard=False)
    check(code == 403, 'an update without the page header is refused (%d)' % code)
    # the update
    code, body = upload(hub_zip(script='#!/bin/sh\necho "fake install $*"\necho "pwd $(pwd)"\nsleep 0.4\necho "sagga_sgqmid built"\n'))
    check(code == 200 and json.loads(body)['version'] == '9.9', 'the update starts (%d %s)' % (code, body))
    st = state_json()['update']
    check(st and st['running'] and st['version'] == '9.9' and st['log'][0].startswith('update 9.9 from sagga-hub-9.9.zip'),
          'the page sees it running (%s)' % st)
    code, body = upload(hub_zip())
    check(code == 409, 'a second update while one runs: 409 (%d)' % code)
    req = urllib.request.Request(base + '/api/install?file=sagga-0.20.fwsc', method='POST')
    try:
        urllib.request.urlopen(req, timeout=5)
        check(False, 'no FM-1 install while the Pi updates')
    except urllib.error.HTTPError as e:
        check(e.code == 400 and json.loads(e.read())['error'] == 'the Pi is updating', 'no FM-1 install while the Pi updates')
    st = wait_done()
    check(st and st['rc'] == 0 and 'fake install --no-pc' in st['log'] and 'sagga_sgqmid built' in st['log'] and st['log'][-1] == 'exit 0',
          'the installer ran with --no-pc, its lines in the log, exit 0 (%s)' % (st and st['log']))
    check(any(ln.startswith('pwd ') and ln.endswith('/sagga-hub-9.9') for ln in st['log']), 'from the zip\'s folder, as install_hub.sh wants')
    end = time.time() + 5.0                             # (0.32.1: the update's shell writes "exit 0" and THEN removes the folder - a
    while time.time() < end and [n for n in os.listdir(up) if n.startswith('stage-')]:   # moment later: on a busy computer the
        time.sleep(0.05)                                # check came first, and failed with nothing wrong)
    check(not [n for n in os.listdir(up) if n.startswith('stage-')], 'the unpacked zip is cleaned up after')
    # a new page process (what install_hub.sh's restart makes) reads the same files
    st2 = FW.State(fw, pr, writer=state.writer, upd_dir=up).update_status()
    check(st2['rc'] == 0 and st2['version'] == '9.9', 'after the restart the page still knows how the update went')
    code, body = upload(hub_zip(top='sagga-hub-9.10', script='#!/bin/sh\necho "no gcc"\nexit 3\n'), name='sagga-hub-9.10.zip')
    st = wait_done()
    check(code == 200 and st['rc'] == 3 and st['version'] == '9.10' and 'no gcc' in st['log'], 'a failing installer: exit 3, on the page (%s)' % st)
    # with systemd: systemd-run, a unit of its own (sagga-fw's restart does not kill it), the PC port kept if it is on
    rec = os.path.join(d, 'sdrun.txt')
    sd = os.path.join(d, 'systemd-run')
    open(sd, 'w').write('#!/bin/sh\necho "$@" > %s\nwhile [ "$1" != "--quiet" ]; do shift; done; shift\n"$@" &\n' % rec)
    os.chmod(sd, 0o755)
    FW.SYSTEMD_RUN = sd
    FW.pc_enabled = lambda: True
    code, body = upload(hub_zip())
    st = wait_done()
    args = open(rec).read().split() if os.path.isfile(rec) else []
    check(code == 200 and args[:2] == ['--unit', args[1]] and args[1].startswith('sagga-update-') and '--collect' in args,
          'systemd-run starts it as a transient unit (%s)' % args[:4])
    check(st['rc'] == 0 and 'fake install' in ' '.join(st['log']) and '--no-pc' not in [w for ln in st['log'][1:] for w in ln.split()],
          'with the PC port on, the installer runs without --no-pc (%s)' % st['log'])
    FW.SYSTEMD_RUN = None
    # the real hub zip passes the check (make_release.sh, the files it really ships)
    mk = os.path.join(ROOT, 'tools', 'make_release.sh')
    if os.path.isfile(mk) and shutil_which('zip') and shutil_which('cc'):
        out = os.path.join(d, 'rel')
        r = subprocess.run(['sh', mk, '0.0.1', out], capture_output=True, text=True, cwd=ROOT)
        zp = os.path.join(out, 'sagga-hub-0.0.1.zip')
        if r.returncode == 0 and os.path.isfile(zp):
            z, top, ver = FW.check_hub_zip(open(zp, 'rb').read())
            check(top == 'sagga-hub-0.0.1' and ver == '0.0.1', 'the zip make_release.sh makes is one the page takes (%s %s)' % (top, ver))
            check(top + '/sagga_pilota.py' in z.namelist() and top + '/sagga_grid_bridge.py' in z.namelist(),
                  '0.42: the zip has the pilot, next to the bridge')
            check(top + '/sagga_giardino.py' in z.namelist() and top + '/giardino/giardino.py' in z.namelist()
                  and top + '/giardino/semi.py' in z.namelist() and not [n for n in z.namelist() if '__pycache__' in n or '/humus/' in n or n.endswith('nucleo.py')],
                  '0.44: the zip has the garden, its mind and its seeds - nothing of HUMUS\'s engine (0.43), no caches')
        else:
            check(False, 'make_release.sh runs (%s)' % r.stderr[-300:])
    else:
        print('  (no make_release.sh / zip / cc here: the real zip is not checked)')
    sh = open(os.path.join(HUB, 'install_hub.sh')).read()
    check('/opt/sagga/hub/VERSION' in sh and 'sagga-hub-*' in sh, 'install_hub.sh writes the version the page shows')
    check('install -m 644 "$HERE/sagga_pilota.py" /opt/sagga/' in sh, '0.42: install_hub.sh installs the pilot next to the bridge (it loads it from its own folder)')
    check('install -m 644 "$HERE/sagga_giardino.py" /opt/sagga/' in sh and 'cp -r "$HERE/giardino" /opt/sagga/giardino.new' in sh,
          '0.43: install_hub.sh installs the garden and its folder next to the bridge')
    # 0.20.2: RaspiMIDIHub's restart puts the root back read-only and may drop its WiFi: last, after everything
    lines = sh.splitlines()
    rmh = [i for i, ln in enumerate(lines) if 'systemctl restart raspimidihub' in ln and not ln.lstrip().startswith('#')]
    last_write = max(i for i, ln in enumerate(lines) if 'remount,ro /' in ln or '/etc/systemd/system' in ln or 'systemctl enable' in ln)
    check(len(rmh) == 1 and rmh[0] > last_write, 'install_hub.sh restarts RaspiMIDIHub once, after its last write (%s > %s)' % (rmh, last_write))
    check('rwroot\ninstall -m 644 "$HERE/hub/sagga-virmidi.service"' in sh and 'rwroot\nsystemctl daemon-reload' in sh,
          'install_hub.sh makes the root writable again before the services')
    check('rwroot\ninstall -d /opt/sagga/hub' in sh and sh.count('    rwroot\n    cc -std=c11') == 2 and '    rwroot\n    for d in "$HERE"/raspimidihub/sagga_*/' in sh,
          '0.23.2: ... and before what follows apt and the compilers: /opt/sagga, the two converters, the SAGGA pages')
    check('systemd-run --unit="$UNIT"' in sh and 'SAGGA_INSTALL_EXIT=' in sh and 'exit "${RC:-1}"' in sh,
          'install_hub.sh runs in a unit of its own and gives back its exit code (a dropped SSH does not stop it)')
    check('SAGGA_DETACHED=1 sh ./install_hub.sh' in open(os.path.join(HUB, 'sagga_fw.py')).read(),
          'the page runs it already detached (no unit inside the unit)')
    FW.HERE = d
    open(os.path.join(d, 'VERSION'), 'w').write('0.20.1\n')
    check(state_json()['version'] == '0.20.1', 'the page shows the hub version')
    # the delete on the read-only boot partition: remount rw, unlink, remount ro
    calls = []
    boot = os.path.join(d, 'boot')
    os.makedirs(os.path.join(boot, 'sagga', 'firmware'))
    open(os.path.join(boot, 'sagga', 'firmware', 'old.fwsc'), 'wb').write(b'o')
    bw = FW.BootWriter(os.path.join(boot, 'sagga', 'firmware'), run=lambda cmd: calls.append(cmd),
                       mounts=lambda: [('/', ['rw']), (boot, ['ro'])], lock=None)
    st3 = FW.State(os.path.join(boot, 'sagga', 'firmware'), pr, writer=bw, upd_dir=up)
    check(st3.delete_package('old.fwsc') is None and not os.path.exists(os.path.join(boot, 'sagga', 'firmware', 'old.fwsc'))
          and calls[0] == ['mount', '-o', 'remount,rw', boot] and calls[-1] == ['mount', '-o', 'remount,ro', boot],
          'Elimina on the read-only boot partition: opened, the file away, closed (%s)' % calls)
    srv.shutdown()


def t_banco():
    print("0.20.3: the ESPLORATORE DEL BANCO on the hub's page: started in a unit of its own, its log and the SEL prompt, "
          "the FM-1 left alone meanwhile, its files to download and kept on the SD, the cells of an interrupted prova")
    d = tempfile.mkdtemp()
    fw, pr, bd = os.path.join(d, 'fw'), os.path.join(d, 'projects'), os.path.join(d, 'run', 'sagga-banco')
    os.makedirs(fw)
    os.makedirs(pr)
    open(os.path.join(fw, 'sagga-0.20.3.fwsc'), 'wb').write(b'x' * 100)
    fake = os.path.join(d, 'fake_banco.py')
    open(fake, 'w').write(r'''import json, os, sys, time
a = sys.argv[1:]
out = a[a.index("--out") + 1]
open(os.path.join(out, "argv.txt"), "w").write(" ".join(a))
q = "20260101-000000"
modo = "matrice" if "--solo-matrice" in a else "rimetti" if "--rimetti" in a else "prova"
st = {"pid": os.getpid(), "started": time.time(), "rc": None, "quando": q, "modo": modo,
      "piano": "fm1" if "--piano" in a and os.path.basename(a[a.index("--piano") + 1]).startswith("fm1") else "banco"}
json.dump(st, open(os.path.join(out, "banco.json"), "w"))
log = open(os.path.join(out, "banco-%s.log" % q), "w")
log.write("LA MATRICE\n  tutto a posto\n"); log.flush()
if modo == "prova":
    log.write(">>> Sull'FM-1: premi SEL per dire si' (20 secondi). Un altro tasto = no.\n"); log.flush()
    time.sleep(1.0)
    log.write("Si'. Si comincia\n"); log.flush()
    open(os.path.join(out, "raccolta-banco-%s.json" % q), "w").write("{}")
open(os.path.join(out, "RAPPORTO-BANCO-%s.md" % q), "w").write("# rapporto\n")
log.write("Raccolta\n"); log.close()
st["rc"] = 0
json.dump(st, open(os.path.join(out, "banco.json"), "w"))
''')
    FW.BANCO = fake
    open(os.path.join(d, 'banco_piano.json'), 'w').write('{}')
    open(os.path.join(d, 'fm1_piano.json'), 'w').write('{}')
    FW.SYSTEMD_RUN = None
    FW.INSTALLER = os.path.join(d, 'none.py')
    state = FW.State(fw, pr, writer=FW.BootWriter(fw, mounts=lambda: [('/', ['rw'])]), upd_dir=os.path.join(d, 'upd'), banco_dir=bd)
    srv = FW.ThreadingHTTPServer(('127.0.0.1', 0), FW.make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % srv.server_address[1]

    def post(path, guard=True):
        req = urllib.request.Request(base + path, data=b'', method='POST', headers={FW.GUARD: '1'} if guard else {})
        try:
            r = urllib.request.urlopen(req, timeout=10)
            return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def get(path):
        try:
            r = urllib.request.urlopen(base + path, timeout=5)
            return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def banco():
        return json.loads(urllib.request.urlopen(base + '/api/state', timeout=5).read())['banco']

    def wait(cond, t=6.0):
        end = time.time() + t
        while time.time() < end:
            b = banco()
            if cond(b):
                return b
            time.sleep(0.05)
        return banco()
    page = get('/')[1]
    check(b'ESPLORATORE DEL BANCO' in page and b"banco('matrice')" in page and b"banco('prova')" in page and b"banco('rimetti')" in page,
          'the page: the banco section, its three buttons')
    b = banco()
    check(not b['running'] and b['rc'] is None and not b['celle'] and not b['files'], 'nothing run yet (%s)' % b)
    code, _ = post('/api/banco?modo=prova', guard=False)
    check(code == 403 and not os.path.exists(os.path.join(bd, 'banco.json')), 'without the page header: refused (%d)' % code)
    code, _ = post('/api/banco?modo=niente')
    check(code == 400, 'an unknown mode: 400 (%d)' % code)
    code, _ = post('/api/banco?modo=prova&stacca=0&sessioni=4')
    b = wait(lambda b: b['ask'])
    check(code == 200 and b['running'] and b['modo'] == 'prova' and b['ask'], 'the prova runs, the page asks for SEL (%d %s)' % (code, b))
    argv = open(os.path.join(bd, 'argv.txt')).read().split()
    check('--non-staccare' in argv and argv[argv.index('--sessioni') + 1] == '4' and argv[argv.index('--celle') + 1] == os.path.join(pr, 'banco', 'celle-staccate.json')
          and argv[argv.index('--piano') + 1] == os.path.join(d, 'banco_piano.json'),
          'the runner gets the options: synths kept, 4 sessions, the cells file on the SD, the banco\'s plan (%s)' % argv)
    st = json.loads(urllib.request.urlopen(base + '/api/state', timeout=5).read())
    check(st['busy'], 'the FM-1 is busy meanwhile')
    code, body = post('/api/banco?modo=matrice')
    check(code == 409, 'a second run: 409 (%d)' % code)
    req = urllib.request.Request(base + '/api/install?file=sagga-0.20.3.fwsc', method='POST')
    try:
        urllib.request.urlopen(req, timeout=5)
        check(False, 'no install while the banco runs')
    except urllib.error.HTTPError as e:
        check(e.code == 400 and 'banco' in json.loads(e.read())['error'], 'no install while the banco runs')
    code, body = post('/api/fm1/send?file=x.sgq', guard=False)
    check(code == 409 and 'banco' in body.decode(), 'the editor does not reach the FM-1 meanwhile (%d)' % code)
    code, body = post('/api/fm1/patterns?file=x.sgq', guard=False)
    check(code == 409 and 'banco' in body.decode(), '... nor with its patterns (0.36) (%d)' % code)
    b = wait(lambda b: not b['running'])
    check(b['rc'] == 0 and not b['ask'] and b['log'][-1] == 'Raccolta', 'finished: rc 0, the log (%s)' % b)
    names = sorted(f['name'] for f in b['files'])
    check(names == ['RAPPORTO-BANCO-20260101-000000.md', 'banco-20260101-000000.log', 'banco.out', 'raccolta-banco-20260101-000000.json'],
          'its files listed, and what the program printed (a crash) (%s)' % names)
    code, body, hd = get('/banco/raccolta-banco-20260101-000000.json')
    check(code == 200 and body == b'{}' and 'attachment' in hd.get('Content-Disposition', ''), 'the raccolta downloads (%d)' % code)
    for bad in ('../banco.json', 'banco.json', 'argv.txt', '..%2F..%2Fetc%2Fpasswd'):
        check(get('/banco/' + bad)[0] == 404, 'only its own files: %s 404' % bad)
    keep = os.path.join(pr, 'banco')
    check(sorted(os.listdir(keep)) == [n for n in names if n != 'banco.out'], 'the files also on the SD (%s)' % (os.listdir(keep) if os.path.isdir(keep) else None))
    shutil_rm = __import__('shutil').rmtree
    shutil_rm(bd)
    b = banco()
    check([f['where'] for f in b['files']] == ['sd'] * 3 and get('/banco/RAPPORTO-BANCO-20260101-000000.md')[0] == 200,
          'after a reboot (/run empty) they are still there, from the SD (%s)' % b['files'])
    # 0.23.2: a Pi without the internet has no clock to trust: today's run can bear an EARLIER time than the three kept
    # from other days - it is the one that must stay
    for old in ('20260105-101010', '20260106-111111', '20260107-121212'):
        for pat in ('raccolta-banco-%s.json', 'RAPPORTO-BANCO-%s.md', 'banco-%s.log'):
            open(os.path.join(keep, pat % old), 'w').write('x')
    os.makedirs(bd, exist_ok=True)
    for pat in ('raccolta-banco-%s.json', 'RAPPORTO-BANCO-%s.md', 'banco-%s.log'):
        open(os.path.join(bd, pat % '20260102-000000'), 'w').write('oggi')
    state._banco_keep(dict(quando='20260102-000000', rc=0))
    left = sorted({n.split('.')[0][-15:] for n in os.listdir(keep) if FW.BANCO_FILE_RE.match(n)})
    check(left == ['20260102-000000', '20260106-111111', '20260107-121212'] and open(os.path.join(keep, 'banco-20260102-000000.log')).read() == 'oggi',
          'three runs stay on the SD: the one just made, whatever its time says, and the two newest of the others (%s)' % left)
    shutil_rm(bd)
    open(os.path.join(keep, 'celle-staccate.json'), 'w').write('{"celle": [1]}')
    check(banco()['celle'], 'the cells of an interrupted prova: the page offers to put them back')
    code, _ = post('/api/banco?modo=rimetti')
    b = wait(lambda b: not b['running'] and b['rc'] is not None)
    check(code == 200 and '--rimetti' in open(os.path.join(bd, 'argv.txt')).read(), 'Rimetti le celle runs it with --rimetti (%d)' % code)
    code, _ = post('/api/banco?modo=matrice')
    wait(lambda b: not b['running'] and b['rc'] is not None)
    check(code == 200 and '--solo-matrice' in open(os.path.join(bd, 'argv.txt')).read(), 'Controlla la matrice: --solo-matrice')
    code, _ = post('/api/banco?modo=prova&piano=fm1')
    b = wait(lambda b: not b['running'] and b['rc'] is not None)
    argv = open(os.path.join(bd, 'argv.txt')).read().split()
    check(code == 200 and argv[argv.index('--piano') + 1] == os.path.join(d, 'fm1_piano.json') and b['piano'] == 'fm1',
          "L'FM-1 completo: the whole FM-1's plan (%d %s)" % (code, argv))
    check(post('/api/banco?modo=prova&piano=altro')[0] == 400, 'an unknown plan: 400')
    # 0.46.2: the plans' WRITTEN sessions - the rows of the sheet of the hand tests. The page says what each plan holds
    # (the sessions, the minutes as the runner counts them, the written ones and their rows) and can ask for those alone
    check(banco().get('piani') == {}, 'a plan without sessions: the page says nothing of it (%s)' % banco().get('piani'))

    def ses(n, rows=None):
        s1 = dict(nome='s%d' % n, eventi=[[0, 1, 0, 0], [50000, 9, 0, 0]])
        if rows is not None:
            s1.update(foglio=True, righe=[dict(id='9.%d/%d' % (n, k)) for k in range(rows)])
        return s1
    json.dump(dict(sessioni=[ses(1, 3), ses(2, 2), ses(3), ses(4), ses(5)]), open(os.path.join(d, 'banco_piano.json'), 'w'))
    json.dump(dict(sessioni=[ses(1), ses(2)]), open(os.path.join(d, 'fm1_piano.json'), 'w'))
    pl = banco().get('piani')
    check(pl == {'banco': dict(sessioni=5, minuti=6, minuti_4=5, scritte=2, minuti_scritte=3, righe=5),
                 'fm1': dict(sessioni=2, minuti=3, minuti_4=3, scritte=0, minuti_scritte=0, righe=0)},
          'the plans as the page says them: five sessions in six minutes, two of them written with five rows (three minutes alone); '
          'a plan with none written (%s)' % pl)
    code, _ = post('/api/banco?modo=prova&foglio=1&sessioni=0')
    wait(lambda b: not b['running'] and b['rc'] is not None)
    argv = open(os.path.join(bd, 'argv.txt')).read().split()
    check(code == 200 and '--foglio' in argv and '--sessioni' not in argv, 'solo le righe del foglio: the runner is told --foglio (%d %s)' % (code, argv))
    code, _ = post('/api/banco?modo=prova')
    wait(lambda b: not b['running'] and b['rc'] is not None)
    check(code == 200 and '--foglio' not in open(os.path.join(bd, 'argv.txt')).read().split(), '... and not when it is not asked')
    check(b'solo le righe del foglio' in page and b"id=\"bri\"" in page and b'RAPPORTO' in page, 'the page: the choice, where the plans are said, what the report holds')
    os.unlink(os.path.join(d, 'fm1_piano.json'))
    check(post('/api/banco?modo=prova&piano=fm1')[0] == 404, 'a plan not installed: 404')
    rec = os.path.join(d, 'sdrun.txt')
    sd = os.path.join(d, 'systemd-run')
    open(sd, 'w').write('#!/bin/sh\necho "$@" > %s\nwhile [ "$1" != "--quiet" ]; do shift; done; shift\n"$@" &\n' % rec)
    os.chmod(sd, 0o755)
    FW.SYSTEMD_RUN = sd
    code, _ = post('/api/banco?modo=matrice')
    wait(lambda b: not b['running'] and b['rc'] is not None)
    args = open(rec).read().split() if os.path.isfile(rec) else []
    check(code == 200 and args[:2] == ['--unit', args[1]] and args[1].startswith('sagga-banco-') and '--collect' in args,
          'with systemd: a unit of its own (the page may restart, the prova goes on) (%s)' % args[:4])
    FW.SYSTEMD_RUN = None
    FW.BANCO = os.path.join(d, 'missing.py')
    code, body = post('/api/banco?modo=prova')
    check(code == 404, 'not installed: said (%d)' % code)
    srv.shutdown()


def shutil_which(x):
    import shutil
    return shutil.which(x)


def t_celle():
    print("0.20.9: the keeper of the FM-1's cells on the hub's page: installed with it, its state on the page, waiting "
          "while the banco runs")
    sh = open(os.path.join(HUB, 'install_hub.sh')).read()
    check('"$HERE/hub/sagga_celle.py" /opt/sagga/hub/' in sh, 'install_hub.sh installs sagga_celle.py')
    mk = os.path.join(ROOT, 'tools', 'make_release.sh')
    if os.path.isfile(mk):
        check('tools/hub/sagga_celle.py' in open(mk).read(), 'make_release.sh puts it in the zip')
    check(FW.sagga_celle is not None and 'id="kc"' in FW.PAGE, 'the page imports it and has its line')
    d = tempfile.mkdtemp()
    fw, pr = os.path.join(d, 'fw'), os.path.join(d, 'projects')
    os.makedirs(fw)
    os.makedirs(pr)
    st = FW.State(fw, pr, upd_dir=os.path.join(d, 'up'), banco_dir=os.path.join(d, 'banco'))
    st.probe = lambda: None
    check(st.snapshot()['celle'] is None, 'no keeper: nothing on the page')

    class API:
        def get(self, path):
            return [] if path == '/api/connections' else [{'client_id': 24, 'name': 'Felucca', 'online': True, 'stable_id': 'fm'}]
    k = FW.sagga_celle.Keeper(API(), path=os.path.join(pr, 'celle-fm1.json'))
    k._event("RaspiMIDIHub aveva perso 2 celle dell'FM-1: rimesse")
    st.keeper = k
    c = st.snapshot()['celle']
    check(c and c['events'][-1][1].startswith('RaspiMIDIHub aveva perso 2') and c['cells'] == 0 and c['waiting'] is False,
          'its last events on the page (%s)' % c)
    os.makedirs(os.path.join(d, 'banco'), exist_ok=True)
    with open(os.path.join(d, 'banco', 'banco.json'), 'w') as f:
        json.dump({'pid': os.getpid(), 'started': time.time(), 'rc': None}, f)
    check(st.snapshot()['celle']['waiting'] is True, 'while the banco runs: waiting')
    check(not [n for n in os.listdir(pr) if n.endswith('.sgq')] and st.projects() == [], 'its memory is no project of the library')


def t_pages_047():
    print("0.47: install_hub.sh and the tablet's pages in RaspiMIDIHub - the Break page taken out (DELETE its instance, its "
          "folder away), a page called SAGGA Motori N renamed SAGGA Engines N (PATCH name), one named by hand left alone; the "
          "slicer and BREAK IN SLICE gone from the page; Nuovo makes the set")
    import http.server
    sh = open(os.path.join(HUB, 'install_hub.sh')).read()
    a, b = sh.find("    python3 - <<'PY' || true\n"), sh.find("\nPY\n")
    check(a > 0 and b > a and sh.find('rm -rf "$PLUG/sagga_break"') > b and 'rm -f /opt/sagga/hub/sagga_slicer.py' in sh
          and 'sagga_slicer.py' not in sh.replace('rm -f /opt/sagga/hub/sagga_slicer.py', ''),
          'install_hub.sh: the pages\' step, then the Break folder away; the slicer not installed, an old one removed')
    snippet = sh[a:b].split('\n', 1)[1]
    rows = [{"id": "sagga_remote-1", "type": "sagga_remote", "name": "SAGGA Remote 1", "status": "running"},
            {"id": "sagga_break-3", "type": "sagga_break", "name": "SAGGA Break 1", "status": "running"},
            {"id": "sagga_motori-2", "type": "sagga_motori", "name": "SAGGA Motori 1", "status": "running"},
            {"id": "sagga_motori-7", "type": "sagga_motori", "name": "le mie tracce", "status": "running"},
            {"id": "sagga_break-9", "type": "sagga_break", "name": "tagli", "status": "stopped"}]
    calls = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _do(self):
            n = int(self.headers.get('Content-Length', '0') or 0)
            body = json.loads(self.rfile.read(n).decode()) if n else None
            calls.append((self.command, self.path, body))
            out = json.dumps(rows if (self.command, self.path) == ('GET', '/api/plugins/instances') else {"status": "ok"}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(out)))
            self.end_headers()
            self.wfile.write(out)
        do_GET = do_PATCH = do_DELETE = do_POST = _do
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        env = dict(os.environ, SAGGA_RMH_API='http://127.0.0.1:%d' % srv.server_address[1])
        r = subprocess.run([sys.executable, '-'], input=snippet, capture_output=True, text=True, env=env, timeout=30)
    finally:
        srv.shutdown()
        srv.server_close()
    check(r.returncode == 0 and calls[:1] == [('GET', '/api/plugins/instances', None)], 'the step asks RaspiMIDIHub for its pages (%s %s)' % (r.returncode, r.stderr[-200:]))
    check(sorted(c[1] for c in calls if c[0] == 'DELETE') == ['/api/plugins/instances/sagga_break-3', '/api/plugins/instances/sagga_break-9'],
          'every page of the kind sagga_break is taken out, whatever its name (%s)' % [c[:2] for c in calls if c[0] == 'DELETE'])
    check([c[1:] for c in calls if c[0] == 'PATCH'] == [('/api/plugins/instances/sagga_motori-2', {"name": "SAGGA Engines 1"})],
          'SAGGA Motori 1 is renamed SAGGA Engines 1; a page named by hand keeps its name (%s)' % [c[1:] for c in calls if c[0] == 'PATCH'])
    check(len(calls) == 4 and 'taken out' in r.stdout and 'SAGGA Engines 1 now' in r.stdout, 'nothing else is asked, and the log says what was done (%s)' % r.stdout.strip()[-200:])
    # RaspiMIDIHub not answering: the step says so and the install goes on (the folder goes all the same)
    r = subprocess.run([sys.executable, '-'], input=snippet, capture_output=True, text=True, env=dict(os.environ, SAGGA_RMH_API='http://127.0.0.1:9'), timeout=30)
    check(r.returncode == 0 and 'does not answer' in r.stdout, 'RaspiMIDIHub does not answer: said, and no error (%s)' % (r.stdout.strip()[-120:] or r.stderr[-120:]))
    # the page and its kinds
    check('BREAK IN SLICE' not in FW.PAGE and '/api/slice' not in FW.PAGE and not hasattr(FW, 'sagga_slicer') and not hasattr(FW, 'slice_request')
          and not os.path.exists(os.path.join(HUB, 'sagga_slicer.py')), '0.47: BREAK IN SLICE is gone from the page, with its slicer')
    plug = os.path.join(ROOT, 'tools', 'raspimidihub')
    check(not os.path.exists(os.path.join(plug, 'sagga_break')) and 'NAME = "SAGGA Engines"' in open(os.path.join(plug, 'sagga_motori', '__init__.py')).read(),
          '0.47: no sagga_break among the pages; the kind sagga_motori is called SAGGA Engines')
    check('Engines' in FW.PAGE and 'Mot' + 'ori' not in FW.PAGE and 'come lo fa l\'FM-1' in FW.PAGE,
          '0.47: the page says Engines, and that Nuovo makes a project as the FM-1 does')


def t_garden_page():
    """0.43: the page's own script draws IL GIARDINO from a state of the bridge (node runs it with a make-believe page):
    what it says, the voices of the tracks, the humus, and every button's onclick is JavaScript that parses"""
    import shutil
    node = shutil.which('node')
    if not node:
        print("  (node non c'e': la pagina del giardino non e' provata nel suo script)")
        return
    js = FW.PAGE.split('<script>', 1)[1].rsplit('</script>', 1)[0]
    check(js.endswith('tick();setInterval(tick,2000);pats();progs();abl();'), "the page's script ends by starting itself")
    js = js[:-len('tick();setInterval(tick,2000);pats();progs();abl();')]
    gd = dict(on=True, playing=True, rules=[12, 14], finita=False, old_fm1=False, ricicla=False, set=dict(since=1700000000.0), phrase_bars=8,
              memoria=dict(fm1=True, frasi=32, scia=37, riciclati=0),
              tracks=[dict(t=0, role='cassa', slot=1, age=2, life=5, gen=2, how='3 variazioni', parents=['T1 cassa', "T3 <b>hat"]),
                      dict(t=5, role="bas'so", slot=3, age=0, life=4, gen=0, how='quello che suonava', parents=[], next='in coda', back=0),
                      dict(t=8, role='accordi', wait='humus'),
                      dict(t=9, role='accordi', next='nasce')],
              humus=dict(count=40, kept=1, old=3, origins={'finito': 30, 'uscito': 6, 'giardino': 3, 'raccolto': 1}, newest=[
                  dict(id="71b9'6b\"0e81", name='T9 accordi', origin='raccolto', kept=True, deaths=2, gen=1, old=False, hits=4, length=32),
                  dict(id='aa00', name='T1 cassa', origin='finito', kept=False, deaths=1, gen=0, old=True, hits=8, length=32)]))
    cases = {
        'grows': dict(grid=dict(mode='grid', alive=True, giardino=gd), giardino=True),
        'off': dict(grid=dict(mode='grid', alive=True, giardino=None), giardino=False),
        'no bridge': dict(grid=dict(mode=None, alive=False, giardino=None), giardino=True),
        'stopped': dict(grid=dict(mode='grid', alive=True, giardino=dict(on=False, error='il giardino non risponde')), giardino=True),
        'old fm1': dict(grid=dict(mode='grid', alive=True, giardino=dict(gd, old_fm1=True), pilota=dict(on=False, old_fm1=True, minutes=20)),
                        giardino=True, pilota=True),
        'recycles': dict(grid=dict(mode='grid', alive=True, giardino=dict(gd, ricicla=True, rules=[12, 13, 15], finita=True)), giardino=True),
        # 0.46: the journey's memory - the seventh slider, what the FM-1's trail holds, how many of its own the garden replaced
        'memory': dict(grid=dict(mode='grid', alive=True, giardino=dict(
            gd, vita=True, clima=dict(acqua=0.5, vento=0.3, incrocio=0.35, innesto=0.25, riposo=0.5, respiro=0.75, memoria=0.25),
            memoria=dict(fm1=True, frasi=16, scia=41, riciclati=5))), giardino=True),
        'memory one': dict(grid=dict(mode='grid', alive=True, giardino=dict(
            gd, vita=True, clima=dict(acqua=0.5, vento=0.3, incrocio=0.35, innesto=0.25, riposo=0.5, respiro=0.75, memoria=0.0),
            memoria=dict(fm1=True, frasi=0, scia=1, riciclati=1), phrase_bars=None)), giardino=True),
        'memory all': dict(grid=dict(mode='grid', alive=True, giardino=dict(
            gd, vita=True, clima=dict(acqua=0.5, vento=0.3, incrocio=0.35, innesto=0.25, riposo=0.5, respiro=0.75, memoria=1.0),
            memoria=dict(fm1=True, frasi=None, scia=127, riciclati=0))), giardino=True),
        'memory old fm1': dict(grid=dict(mode='grid', alive=True, giardino=dict(
            gd, vita=True, clima=dict(acqua=0.5, vento=0.3, incrocio=0.35, innesto=0.25, riposo=0.5, respiro=0.75, memoria=0.5),
            memoria=dict(fm1=False, frasi=32, scia=None, riciclati=0))), giardino=True),
        # 0.45: the life of a voice - the climate's sliders, what each track is in the band, where its voice is in its life
        'life': dict(grid=dict(mode='grid', alive=True, giardino=dict(
            gd, vita=True, clima=dict(acqua=0.5, vento=0.3, incrocio=0.35, innesto=0.25, riposo=0.5, respiro=0.75, memoria=0.5),
            tracks=[dict(t=2, role='hat', habit='erba', slot=1, age=0, life=5, gen=1, how='2 variazioni', parents=[], phase='cresce', rest_after=1),
                    dict(t=7, role='lead', habit='fiori', rests=2, next='pronta'),
                    dict(t=8, role='accordi', habit='fiori', slot=0, age=3, life=4, gen=0, how='quello che suonava', parents=[], phase='appassisce'),
                    dict(t=10, role='lead', habit='fiori', wait='energia'),
                    dict(t=6, role='arp', habit='fiori', rests=0, next='pronta', wait='solo'),
                    dict(t=11, role='arp', habit='fiori', rests=0, next='pronta', wait='sezione'),
                    dict(t=0, role='cassa', habit='terra', slot=0, age=1, life=12, gen=0, how='quello che suonava', parents=[], phase='fiorisce')])),
            giardino=True),
        'life old fm1': dict(grid=dict(mode='grid', alive=True, giardino=dict(
            gd, vita=False, clima=dict(acqua=0.5, vento=0.3, incrocio=0.35, innesto=0.25, riposo=0.5, respiro=0.75, memoria=0.5),
            memoria=dict(fm1=False, frasi=32, scia=None, riciclati=0))), giardino=True),
        'just started': dict(grid=dict(mode='grid', alive=True, giardino=dict(on=True, old_fm1=False)), giardino=True),
        'humus regista': dict(grid=dict(mode='grid', alive=True, giardino=dict(on=False, refused='regista'),
                                        pilota=dict(on=False, refused='regista')), giardino=True, pilota=True),
        'no file': dict(grid=dict(mode='grid', alive=True, giardino=dict(on=False, refused='file')), giardino=True),
    }
    harness = r"""
const els={};const KEEP=['gdst','gdv','gdh','ilst'];
function el(id){if(!els[id])els[id]={id,innerHTML:'',textContent:'',style:{},disabled:false,value:'',scrollTop:0,clientHeight:0,scrollHeight:0,dataset:{},
  addEventListener(){},querySelectorAll(){return []},appendChild(){}};return els[id];}
global.document={getElementById:el,querySelectorAll(){return []},createElement(){return el('x'+Math.random())},addEventListener(){}};
global.window=global;global.location={hash:''};global.localStorage={getItem(){return null},setItem(){}};
global.confirm=()=>true;global.setTimeout=()=>0;global.setInterval=()=>0;
const BASE={version:'0.44.0',pilota:false,packages:[],projects:[],busy:false,job:null,result:null,log:[],device:null,update:null,banco:{},celle:null,pagine:'larghe'};
let STATE;global.fetch=async(u)=>({ok:true,json:async()=>STATE,text:async()=>''});
""" + js + r"""
(async()=>{const out={};const CASES=JSON.parse(process.argv[2]);
for(const k of Object.keys(CASES)){STATE=Object.assign({},BASE,CASES[k]);for(const i of ['gdst','gdv','gdh'])el(i).innerHTML='';
  await tick();const all=els.gdv.innerHTML+els.gdh.innerHTML;const re=/onclick="([^"]*)"/g;let m,bad=[],n=0;
  while((m=re.exec(all))){const code=m[1].replace(/&quot;/g,'"').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');
    try{new Function(code);n++;}catch(e){bad.push(code);}}
  const sl={};for(const c of ['acqua','vento','incrocio','innesto','riposo','respiro','memoria'])sl[c]=[el('gc_'+c).value,el('gcn_'+c).textContent];
  out[k]={st:els.gdst.innerHTML,v:els.gdv.innerHTML,h:els.gdh.innerHTML,n,bad,pilot:el('ilst').innerHTML,
          c:el('gdc').innerHTML,cd:el('gdc').style.display,sl,note:el('gdcv').innerHTML};}
console.log(JSON.stringify(out));})().catch(e=>{console.log('ERROR '+e.stack);process.exit(1);});
"""
    d = tempfile.mkdtemp()
    f = os.path.join(d, 'pagina.js')
    open(f, 'w').write(harness)
    r = subprocess.run([node, f, json.dumps(cases)], capture_output=True, text=True, timeout=60)
    check(r.returncode == 0, "the page's script runs (%s)" % (r.stdout + r.stderr)[-300:])
    if r.returncode:
        return
    out = json.loads(r.stdout.strip().splitlines()[-1])
    g = out['grows']
    check('<b>attivo</b>' in g['st'] and 'T1 T6 T9 T10' in g['st'] and '&middot; FREEZE' in g['st'] and 'MUTATE spento' in g['st'] and 'AUTO spento' not in g['st']
          and 'ricicla' not in g['st'] and 'gelato' not in g['st'] and 'senza vento' not in g['st'] and 'vista AUTO' not in g['st'],
          'growing: what it does, on which tracks, FREEZE on, MUTATE off - by their names of 0.47 (0.43-0.46: gelato, senza vento) (%s)' % g['st'])
    check('<b>T1</b> <small>cassa</small> P2 <small>3 variazioni &middot; generazione 2 &middot; frase 3 di 5 &middot; da T1 cassa + T3 &lt;b&gt;hat</small>' in g['v']
          and "traccia:1})" in g['v'] and "traccia:6})" in g['v'] and "bas'so" in g['v'],
          "a voice of the garden: its pattern, how it was born, its generation, its life, its parents - shown as text; RACCOGLI with the track's number (%s)" % g['v'])
    check('P4 <small>quello che suonava &middot; frase 1 di 4</small> <small>&rarr; torna P1: in coda</small>' in g['v'],
          '... a pattern of the player\'s adopted, and the one that comes back next, queued')
    check("aspetta che qualcosa finisca" in g['v'] and '&rarr; un pattern nuovo: nasce' in g['v'],
          '... a track that waits for the humus, one whose new pattern is on its way')
    check('40 semi, 1 conservati, 3 di set passati' in g['h'] and 'sostituito 30' in g['h'] and 'uscito 6' in g['h'] and 'voce del giardino 3' in g['h']
          and '>lascia<' in g['h'] and '>conserva<' in g['h'] and 'data-s="71b9\'6b&quot;0e81"' in g['h'] and '8 colpi su 32 step' in g['h']
          and 'di un set passato' in g['h'] and 'generazione 1' in g['h'],
          'the humus of the set: how many, kept, of older sets, how they ended; a kept seed can be left, another kept; the seed in a data attribute (%s)' % g['h'])
    check(g['h'].startswith('<details ontoggle="GH=this.open?1:0"><summary class="dev"><b>humus del set</b>') and g['h'].endswith('</details>')
          and g['h'].index('</summary>') < g['h'].index('>conserva<') and '<details' not in g['v'] and '<b>raccogli</b>: quel pattern diventa tuo' in g['v'],
          "0.47.3: the seeds are in a list closed until it is tapped (how many they are stays in sight); what RACCOGLI does is said once, under the voices")
    check(g['n'] == 8 and not g['bad'], 'every button of the garden (four RACCOGLI, two a seed) is JavaScript that parses (%d, %s)' % (g['n'], g['bad']))
    lf = out['life']
    check(lf['cd'] == '' and lf['sl'] == {'acqua': [50, '50%'], 'vento': [30, '30%'], 'incrocio': [35, '35%'], 'innesto': [25, '25%'], 'riposo': [50, '50%'],
                                         'respiro': [75, '75%'], 'memoria': [50, '32 frasi (256 battute)']} and lf['c'].count('type="range"') == 7
          and "gcmd({cmd:'clima',riposo:this.value/100})" in lf['c'] and "gcmd({cmd:'clima',memoria:this.value/100})" in lf['c'],
          '0.45 the climate: the sliders where the garden has them (0.46: seven), each moved asks the garden (%s)' % lf['sl'])
    check(lf['note'] == 'memoria: la cronologia dell\'FM-1 ricorda 37 frasi',
          '0.46 the journey\'s memory: how many phrases stay whole - in phrases and in bars of this phrase length - and what the FM-1\'s trail holds (%s)' % lf['note'])
    mm = out['memory']
    check(mm['sl']['memoria'] == [25, '16 frasi (128 battute)']
          and mm['note'] == 'memoria: la cronologia dell\'FM-1 ricorda 41 frasi &middot; in questo set 5 pattern del giardino hanno lasciato il posto a uno nuovo',
          '... a quarter: 16 phrases; and how many of its own patterns the garden replaced this set (%s | %s)' % (mm['sl']['memoria'], mm['note']))
    m1 = out['memory one']
    check(m1['sl']['memoria'] == [0, '0 frasi'] and '1 frase &middot; in questo set 1 pattern del giardino ha lasciato' in m1['note'],
          '... none to keep, one phrase in the trail, one replaced: said in the singular (%s | %s)' % (m1['sl']['memoria'], m1['note']))
    ma = out['memory all']
    check(ma['sl']['memoria'] == [100, 'tutto'] and ma['note'] == 'memoria: tutte le frasi suonate restano intere; a traccia piena tornano i pattern che la traccia ha',
          '... the slider at its top: all of the journey - a full track gets back what it has (%s | %s)' % (ma['sl']['memoria'], ma['note']))
    mo = out['memory old fm1']
    check('prima della 0.46' in mo['note'] and 'Aggiornalo alla <b>0.46</b>' in mo['note'] and '0.45</b>' not in mo['note'],
          '... an FM-1 of 0.45: the page says the memory is not there and what the garden does instead (%s)' % mo['note'])
    check('<b>T3</b> <small>hat &middot; pause corte</small> P2 <small>2 variazioni &middot; generazione 1 &middot; frase 1 di 5 &middot; <b>fade in</b> &middot; poi una pausa</small>' in lf['v'],
          '... a voice that grows, what its track is in the band, that it will rest (%s)' % lf['v'][:400])
    check('<b>T8</b> <small>lead &middot; pause lunghe</small>  <small><b>in pausa</b> ancora 2 frasi</small> <small>&rarr; un pattern nuovo: pronta</small>' in lf['v']
          and '<b>fade out</b>' in lf['v'] and "aspetta l'energia" in lf['v'] and 'niente ancora' not in lf['v']
          and 'frase 2 di 12 &middot; da' not in lf['v'] and '<b>fiorisce</b>' not in lf['v'],
          '... one that rests and what comes after it, one that withers, one that waits for the energy; a voice in bloom says nothing more')
    check('<b>T7</b> <small>arp &middot; pause lunghe</small>  <small><b>in pausa</b></small> <small>&rarr; un pattern nuovo: pronta</small> <small>aspetta: c\'&egrave; un solo (o un BREAK)' in lf['v'],
          '... one whose rest is over and that waits for a solo of the player\'s to end: its next one is ready, and the page says why it does not come in')
    check('<b>T12</b> <small>arp &middot; pause lunghe</small>  <small><b>in pausa</b></small> <small>&rarr; un pattern nuovo: pronta</small> <small>aspetta: l\'FM-1 non la fa entrare adesso (una sezione del pilota' in lf['v'],
          '... and one the FM-1 does not let in while a section of the pilot\'s keeps its group out (0.45.1)')
    lo = out['life old fm1']
    check('0.44' in lo['note'] and 'Aggiornalo alla <b>0.45</b>' in lo['note'] and 'Aggiornalo alla <b>0.46</b>' in lo['note']
          and out['off']['cd'] == 'none' and out['just started']['cd'] == 'none',
          '... an FM-1 of 0.44: the page says what the garden cannot do with it; no garden, no status yet: no sliders (%s)' % lo['note'])
    rc = out['recycles']
    check('ricicla' not in rc['st'] and 'OUTRO finito' in rc['st'] and 'MUTATE spento' not in rc['st'] and 'FREEZE' not in rc['st'],
          'OUTRO done: said (0.46: "ricicla" is no state of the page any more) (%s)' % rc['st'])
    check(out['off']['st'].startswith('<b>spento</b>') and not out['off']['v'] and not out['off']['h'], 'off: says so, nothing else')
    check('non gira' in out['no bridge']['st'], 'no bridge: says so')
    check('prima della 0.44: aggiornalo' in out['old fm1']['st'] and 'prima della' not in g['st'] and 'prima della 0.44: aggiornalo' in out['old fm1']['pilot'],
          "an FM-1 before 0.44: the garden's box and the pilot's say to update it")
    js_ = out['just started']
    check('aspetta PLAY' in js_['st'] and 'nessuna traccia' in js_['st'] and 'vista AUTO' in js_['st'] and 'MUTATE spento' not in js_['st'] and 'AUTO spento' not in js_['st'] and not js_['v'] and not js_['h'],
          "the garden just started (the worker has said nothing yet): waiting, and no rule said to be off (%s)" % js_['st'])
    hr = out['humus regista']
    check('disinstalla.sh' in hr['st'] and 'disinstalla.sh' in hr['pilot'] and not hr['v'],
          "HUMUS REGISTA in the bridge: the garden's and the pilot's boxes say how to take it away (%s | %s)" % (hr['st'], hr['pilot']))
    check('aggiorna il Pi' in out['no file']['st'], "a file of the garden missing: update the Pi")
    check(out['stopped']['st'].startswith('<b>fermo</b>') and 'non risponde' in out['stopped']['st'] and not out['stopped']['v'],
          'stopped by an error: says what, and no voices')


def main():
    for t in (t_packets, t_c_header, t_pc_link, t_fw_page, t_patterns, t_vocabolario, t_progressions, t_update_delete, t_banco, t_celle,
              t_pages_047, t_garden_page):
        try:
            t()
        except Exception as e:
            import traceback
            traceback.print_exc()
            FAILS.append('%s raised %r' % (t.__name__, e))
    print('sagga hub: %d checks, %d failures' % (CHECKS[0], len(FAILS)))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
