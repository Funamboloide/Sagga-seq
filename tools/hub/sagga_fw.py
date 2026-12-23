#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA HUB: the firmware library, a small web page on the Pi (port 8090).

It keeps the FM-1 packages (.fwsc) in a folder, shows which firmware the connected FM-1 runs, installs the one you
pick (fm1_install.py over USB-MIDI, through the hub), takes new packages by upload, and lists the projects the grid
bridge exported (.sgq) for download. 0.13: BREAK, a drum loop (WAV) cut into slices for a sampler (sagga_slicer.py),
back as a zip. 0.20.1: a package away (Elimina), and the Pi updates itself from a sagga-hub-X.zip uploaded here
(checked, unpacked in /run, install_hub.sh run in a unit of its own: it restarts this page). 0.20.3: the ESPLORATORE
DEL BANCO (sagga_banco.py, in a unit of its own too): the matrix checked, the FM-1, the pages and the grid tested
together; its log here, its files to download. 0.32.3: DA ABLETON, the MIDI clips exported from Ableton made a project of
steps in the library (sagga_ableton.py), each part on the channel of its machine (the table on the page). 0.32.6: its box
for the M8's note (N): the drums for the M8s arrive on it; the table says the machine of the channel written. Standard
library only.

    sudo python3 sagga_fw.py [--dir /boot/firmware/sagga/firmware] [--projects /boot/firmware/sagga] [--port 8090]
"""
import argparse
import email.parser
import email.policy
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import contextlib
import tempfile
import threading
import time
import urllib.parse
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
INSTALLER = os.environ.get('FM1_INSTALL', os.path.join(HERE, 'fm1_install.py'))
SGQMID = os.environ.get('SAGGA_SGQMID', os.path.join(HERE, 'sagga_sgqmid'))    # 0.11: .sgq <-> .mid (tools/sgqmid, built on the Pi)
sys.path.insert(0, HERE)
import sagga_patterns                                                            # noqa: E402  (0.11: the Pi's patterns)
import sagga_progs                                                               # noqa: E402  (0.11: the Pi's progressions)
import sagga_slicer                                                              # noqa: E402  (0.13: a break into slices)
import sagga_editor                                                              # noqa: E402  (0.14: the projects' web editor)
try:
    import sagga_ableton                                                         # noqa: E402  (0.32.3: Ableton's clips -> steps)
except ImportError:                                                              # (never the page down for it)
    sagga_ableton = None
try:
    import sagga_celle                                                           # noqa: E402  (0.20.9: the FM-1's cells kept)
except ImportError:                                                              # (never the page down for it)
    sagga_celle = None
EDITOR = os.path.join(HERE, 'editor.html')                                       # 0.14: its page
UPDATE_DIR = os.environ.get('SAGGA_UPDATE_DIR', '/run/sagga-update')              # 0.20.1: the Pi's update (tmpfs: gone at reboot)
SYSTEMD_RUN = shutil.which('systemd-run')                                        # 0.20.1: the installer outside this service
HUB_TOP_RE = re.compile(r'^sagga-hub-([0-9][0-9A-Za-z.\-]*)$')
HUB_NEEDS = ('install_hub.sh', 'hub/sagga_fw.py', 'hub/sagga-fw.service', 'fm1_install.py', 'sagga_grid_bridge.py')
GRID_STATE, GRID_SIDES, GRID_SERVICE = '/run/sagga-grid.json', 'grid_sides.json', 'sagga-grid-bridge'   # 0.33 (sagga_grid_bridge.py)
# 0.34.2: the SAGGA pages of RaspiMIDIHub wide or tall - the word the pages read when the hub starts (tools/raspimidihub:
# _pages), in a file with the projects; RaspiMIDIHub's unit, started again when the word changes
PAGES_FILE, HUB_SERVICE = 'pagine.txt', 'raspimidihub'
PILOT_FILE = 'pilota.txt'                                   # 0.42: the pilot in the grid's bridge (sagga_grid_bridge.py PILOT_FILE)
GARDEN_FILE = 'giardino.txt'                                # 0.43: the garden in the grid's bridge (sagga_grid_bridge.py GARDEN_FILE)
GARDEN_CMD = 'giardino-cmd.json'                            # 0.43: what the page asks the garden (sagga_giardino.py CMD_FILE)
GARDEN_SETTINGS = 'giardino.json'                           # 0.44: its settings, with the projects (sagga_giardino.py SETTINGS_FILE)
GARDEN_CLIMATE = ('acqua', 'vento', 'incrocio', 'innesto', 'riposo', 'respiro', 'memoria')   # 0.45: the page's sliders, each 0..1 (giardino.py CLIMATE; 0.46: memoria)
CONTROL_DIR = os.environ.get('SAGGA_CONTROL', '/run/sagga')  # (the bridge's: sagga_grid_bridge.py CONTROL_DIR)
PILOT_ON = ('acceso', 'on', 'si', 's\u00ec', '1', 'yes')     # (the words the bridge takes for on: PILOT_ON there)
PAGES_WORDS = {'larghe': 'larghe', 'wide': 'larghe', 'strette': 'strette', 'tall': 'strette'}
GUARD = 'X-Sagga-Hub'          # 0.20.1: the page's own requests carry it (a form of another site cannot: no CSRF)
BANCO = os.path.join(HERE, 'sagga_banco.py')                                    # 0.20.3: the banco's explorer
BANCO_DIR = os.environ.get('SAGGA_BANCO_DIR', '/run/sagga-banco')               # ... its log and files (tmpfs)
BANCO_FILE_RE = re.compile(r'^(raccolta-banco-[0-9-]+\.json|RAPPORTO-BANCO-[0-9-]+\.md|banco-[0-9-]+\.log|banco\.out)$')


def hub_version():
    """0.20.1: the version install_hub.sh wrote next to this file ('' before 0.20.1)"""
    try:
        with open(os.path.join(HERE, 'VERSION')) as f:
            return f.read().strip()[:32]
    except OSError:
        return ''


def pc_enabled():
    """0.20.1: is the PC port's service on here (install_hub.sh without --no-pc)? An update keeps what is there"""
    try:
        return subprocess.run(['systemctl', 'is-enabled', '--quiet', 'sagga-pc-link'], timeout=5).returncode == 0
    except Exception:
        return False


class UpdateError(Exception):
    def __init__(self, msg, code=400):
        Exception.__init__(self, msg)
        self.code = code


def check_hub_zip(data, limit=64 * 1024 * 1024):
    """0.20.1: a sagga-hub zip as make_release.sh makes it -> (ZipFile, top folder, version), or UpdateError saying
    what is wrong: one folder sagga-hub-X, no path out of it, no links, the files install_hub.sh needs, a page that
    is Python (a broken one would take this page, and with it the next update, away) and still has the update (an
    older hub would leave the Pi updatable by SSH only)"""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        infos = z.infolist()
    except (zipfile.BadZipFile, ValueError, OSError):
        raise UpdateError('non è uno zip')
    if not infos or len(infos) > 4000:
        raise UpdateError('uno zip vuoto o con troppi file')
    tops, names, total = set(), set(), 0
    for i in infos:
        n = i.filename
        if n.startswith('/') or '\\' in n or ':' in n or any(part == '..' for part in n.split('/')):
            raise UpdateError('un percorso fuori dalla cartella: %s' % n)
        if (i.external_attr >> 16) & 0o170000 == 0o120000:
            raise UpdateError('un collegamento (symlink): %s' % n)
        if i.flag_bits & 0x1:
            raise UpdateError('uno zip con la password')
        tops.add(n.split('/')[0])
        names.add(n)
        total += i.file_size
    if len(tops) != 1:
        raise UpdateError('lo zip deve avere una cartella sola, sagga-hub-X (ne ha %d)' % len(tops))
    top = tops.pop()
    m = HUB_TOP_RE.match(top)
    if not m:
        raise UpdateError('la cartella si chiama %s: serve sagga-hub-X (lo zip del Pi, non il sorgente)' % top)
    if total > limit:
        raise UpdateError('troppo grande, aperto: %d MB' % (total >> 20))
    for need in HUB_NEEDS:
        if top + '/' + need not in names:
            raise UpdateError('manca %s' % need)
    try:
        if not z.read(top + '/install_hub.sh').startswith(b'#!/bin/sh'):
            raise UpdateError('install_hub.sh non è lo script del hub')
        page = z.read(top + '/hub/sagga_fw.py')
        compile(page, 'sagga_fw.py', 'exec')
        if b"'/api/update'" not in page:
            raise UpdateError('la pagina di questo zip non sa aggiornarsi (prima della 0.20.1): dopo, il Pi si '
                              'aggiornerebbe solo da SSH. Se lo vuoi davvero, installalo da SSH')
    except SyntaxError as e:
        raise UpdateError('hub/sagga_fw.py non è Python valido (riga %s)' % e.lineno)
    except (zipfile.BadZipFile, RuntimeError, OSError, ValueError) as e:
        raise UpdateError('lo zip è rovinato: %s' % e)
    return z, top, m.group(1)


def sgqmid(cmd, src, dst, extra=None):
    """run the converter; returns (ok, its message)"""
    if not os.path.isfile(SGQMID):
        return False, 'convertitore non installato (sagga_sgqmid)'
    try:
        r = subprocess.run([SGQMID, cmd, src, dst] + ([extra] if extra else []), capture_output=True, text=True, timeout=30)
    except Exception as e:
        return False, str(e)
    return r.returncode == 0, (r.stderr or r.stdout).strip()
def alsa_key(path='/proc/asound/seq/clients'):
    """ALSA's sequencer clients now (numbers and names), or None where there is no such file. 0.22: probe() asks the
    FM-1 who it is only when this has changed. Read from /proc on purpose: every question through the installer starts
    a Python and makes an ALSA client, and RaspiMIDIHub scans its devices again whenever a client comes or goes"""
    try:
        with open(path) as f:
            return tuple(re.findall(r'^Client\s+(\d+)\s*:\s*"(.*?)"', f.read(), re.M))
    except OSError:
        return None


IDENT_RE = re.compile(r'^((?:ota-)?FM-1_\S+)\s+\[([^\]]+)\]\s+port:\s*(.*)$', re.M)   # (0.23.2: also an FM-1 left in its
#                                                  update loader - "ota-FM-1_973  [update loader (update not finished)]": the page said no FM-1)
PROBE_RE = re.compile(r'fm-1|felucca|ota|composite|sinco|usb-midi', re.I)   # the ports fm1_install.py asks (its PORT_RE)
PROBE_RETRY = (6.0, 20.0, 60.0)        # 0.23.2: an FM-1 that is there and does not answer is asked again after so long, then left


def fm1_usb():
    """0.23.2: which appearance of the FM-1 on the USB this is (the keeper's: its number on the bus and its sound card
    as the kernel made them - new ones whenever the FM-1 restarted, also when its ALSA client came back with the same
    number and name), or None"""
    if sagga_celle is None:
        return None
    try:
        return sagga_celle.usb_instance(sagga_celle.fm1_usb_path())
    except Exception:
        return None


def read_mounts(path='/proc/mounts'):
    try:
        with open(path) as f:
            return [(ln.split()[1], ln.split()[3].split(',')) for ln in f if len(ln.split()) > 3]
    except OSError:
        return []


class BootWriter:
    """writes in a folder that may sit on a partition mounted read-only (RaspiMIDIHub's /boot/firmware): remounted
    read-write for the write only, under RaspiMIDIHub's own lock, like the grid bridge does"""
    LOCK = '/run/raspimidihub/boot-rw.lock'

    def __init__(self, folder, run=None, mounts=None, lock=LOCK):
        self.folder, self.lock = folder, lock
        self.run = run or (lambda cmd: subprocess.run(cmd, check=True, capture_output=True, timeout=10))
        self.mounts = mounts or read_mounts

    def _mount_of(self, path):
        path = os.path.abspath(path)
        best, ro = '/', False
        for mp, opts in self.mounts():
            if (path == mp or path.startswith(mp.rstrip('/') + '/')) and len(mp) >= len(best):
                best, ro = mp, 'ro' in opts
        return best, ro

    @contextlib.contextmanager
    def writable(self):
        mp, ro = self._mount_of(self.folder)
        if not ro:
            os.makedirs(self.folder, exist_ok=True)
            yield
            return
        if mp == '/':
            raise OSError('%s is on the read-only root file system' % self.folder)
        fd = None
        if self.lock and os.path.isdir(os.path.dirname(self.lock)):
            try:
                import fcntl
                fd = os.open(self.lock, os.O_CREAT | os.O_WRONLY, 0o600)
                fcntl.flock(fd, fcntl.LOCK_EX)
            except (OSError, ImportError):
                fd = None
        try:
            self.run(['mount', '-o', 'remount,rw', mp])
            try:
                os.makedirs(self.folder, exist_ok=True)
                yield
                try:
                    self.run(['sync'])
                except Exception:
                    pass
            finally:
                try:
                    self.run(['mount', '-o', 'remount,ro', mp])
                except Exception:
                    pass
        finally:
            if fd is not None:
                os.close(fd)

    def write(self, path, data):
        with self.writable():
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)   # (0.14: the editor's versions folder)
            tmp = path + '.part'
            with open(tmp, 'wb') as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        return path

    def remove(self, path):
        """0.14: a file away (an old version of the editor's)"""
        with self.writable():
            os.unlink(path)


class State:
    """what the page shows: the folders, the FM-1 seen last, the install running (one at a time)"""
    def __init__(self, fw_dir, proj_dir, writer=None, pat_writer=None, upd_dir=None, banco_dir=None):
        self.fw_dir, self.proj_dir = fw_dir, proj_dir
        self.upd_dir = upd_dir or UPDATE_DIR                # 0.20.1: the Pi's update (its log survives this page's restart)
        self.banco_dir = banco_dir or BANCO_DIR             # 0.20.3: the banco's explorer
        self._plans = {}                                    # 0.46.2: what each plan of the banco's holds (read once a file)
        self.writer = writer or BootWriter(fw_dir)
        self.keeper = None                                  # 0.20.9: the keeper of the FM-1's cells (main starts it)
        pat_dir = os.path.join(proj_dir, 'patterns')                     # 0.11: the patterns the grid bridge serves
        self.patterns = sagga_patterns.Patterns(pat_dir, writer=(pat_writer or BootWriter(pat_dir)).write)
        prog_dir = os.path.join(proj_dir, 'progressions')                # 0.11: the progressions the grid bridge serves
        self.progs = sagga_progs.Progressions(prog_dir, writer=(pat_writer or BootWriter(prog_dir)).write)
        for lib in (self.patterns, self.progs):                          # 0.29: yours of the four genres that left go where they went
            try:
                lib.retire()
            except Exception as e:                                       # (a folder that cannot be written now: next start)
                print('sagga hub: the genres of 0.28 not moved yet: %s' % e, file=sys.stderr)
        try:                                                             # 0.34: the stock patterns in your files: the phrases of two bars
            n = self.patterns.restock()
            if n:
                print('sagga hub: 0.34, the stock patterns of %d genre files of yours are the phrases of two bars now (yours kept after them)' % n, file=sys.stderr)
        except Exception as e:
            print('sagga hub: the stock patterns of 0.34 not in your files yet: %s' % e, file=sys.stderr)
        try:                                                             # 0.37.2: the live's vocabulary, first in your files too
            n = self.patterns.vocabolario()
            if n:
                print('sagga hub: 0.37.2, the live\'s vocabulary went into %d genre file(s) of yours, before your patterns' % n, file=sys.stderr)
        except Exception as e:
            print('sagga hub: the live\'s vocabulary not in your files yet: %s' % e, file=sys.stderr)
        self.editor = sagga_editor.Editor(proj_dir, self.writer)       # 0.14: the projects' web editor
        self.lock = threading.Lock()
        self.proc = None                                    # the install running
        self.log = []                                       # its lines (and the last probe's)
        self.job = None                                     # the package being installed
        self.result = None                                  # 'ok' / 'failed N' of the last install
        self.device = None                                  # (identity, mode, port) of the FM-1 seen last
        self.device_at = 0
        self.device_key = None                              # 0.22: ALSA's clients when the FM-1 was asked last (0.23.2: fm1_key)
        self.alsa_key = alsa_key
        self.usb_key = fm1_usb                              # 0.23.2
        self.retries = 0                                    # 0.23.2: an FM-1 there and silent: how many times asked again
        self.watched = False                                # 0.23.2: watch_fm1 runs (main starts it): the page only shows what it found
        self.probes = 0                                     # how many times the installer was asked (the tests count them)

    def packages(self):
        out = []
        try:
            for n in sorted(os.listdir(self.fw_dir)):
                if n.lower().endswith('.fwsc'):
                    p = os.path.join(self.fw_dir, n)
                    out.append(dict(name=n, size=os.path.getsize(p), mtime=int(os.path.getmtime(p))))
        except OSError:
            pass
        return out

    def projects(self):
        out = []
        try:
            for n in sorted(os.listdir(self.proj_dir)):
                if n.lower().endswith('.sgq'):
                    p = os.path.join(self.proj_dir, n)
                    out.append(dict(name=n, size=os.path.getsize(p), mtime=int(os.path.getmtime(p))))
        except OSError:
            pass
        return out

    def busy(self):
        """an install running, or the banco's explorer (0.20.3: it holds the FM-1 the whole time)"""
        return (self.proc is not None and self.proc.poll() is None) or self.banco_running()

    # ---- 0.20.3 the ESPLORATORE DEL BANCO: sagga_banco.py in a unit of its own (it survives this page's restarts);
    # its state from its files: banco.json (pid, rc), banco-<ts>.log
    def _bfile(self, name):
        return os.path.join(self.banco_dir, name)

    def banco_cells(self):
        return os.path.join(self.proj_dir, 'banco', 'celle-staccate.json')

    def _banco_meta(self):
        try:
            with open(self._bfile('banco.json')) as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def banco_running(self):
        m = self._banco_meta()
        if not m or m.get('rc') is not None:
            return False
        pid = m.get('pid')
        if not pid:
            return time.time() - m.get('started', 0) < 20         # (started, not yet written its own pid)
        try:
            os.kill(int(pid), 0)
            return True
        except (OSError, ValueError):
            return False

    def banco_files(self):
        out = []
        for folder, where in ((self.banco_dir, 'run'), (os.path.join(self.proj_dir, 'banco'), 'sd')):
            try:
                for n in sorted(os.listdir(folder), reverse=True):
                    if BANCO_FILE_RE.match(n) and not any(x['name'] == n for x in out):
                        out.append(dict(name=n, size=os.path.getsize(os.path.join(folder, n)), where=where))
            except OSError:
                pass
        return out[:12]

    def banco_file(self, name):
        """the path of a file of the banco's (the newest copy), or None"""
        name = os.path.basename(name or '')
        if not BANCO_FILE_RE.match(name):
            return None
        for folder in (self.banco_dir, os.path.join(self.proj_dir, 'banco')):
            p = os.path.join(folder, name)
            if os.path.isfile(p):
                return p
        return None

    def banco_plans(self):
        """0.46.2: what each of the two plans holds - its sessions and the minutes they take, and of those the WRITTEN
        ones, which do the rows of the sheet of the hand tests (the runner's --foglio plays them alone) - read once a
        file (a plan is some megabytes: kept until the file changes) -> {"banco": {...}, "fm1": {...}}"""
        out = {}
        for k in ('banco', 'fm1'):
            p = os.path.join(os.path.dirname(BANCO), '%s_piano.json' % k)
            try:
                key = (os.path.getmtime(p), os.path.getsize(p))
            except OSError:
                continue
            c = self._plans.get(k)
            if c is None or c[0] != key:
                info = None
                try:
                    with open(p, encoding='utf-8') as f:
                        ses = json.load(f).get('sessioni') or []

                    def mins(ss):                           # (as the runner counts them: the music, ten seconds a restart)
                        return int(round((sum(s['eventi'][-1][0] for s in ss) / 1000.0 + 10 * len(ss)) / 60.0 + 1))
                    w = [s for s in ses if s.get('foglio')]
                    if ses:
                        info = dict(sessioni=len(ses), minuti=mins(ses), minuti_4=mins(ses[:4]), scritte=len(w),
                                    minuti_scritte=mins(w) if w else 0, righe=sum(len(s.get('righe') or []) for s in w))
                except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
                    info = None
                c = self._plans[k] = (key, info)
            if c[1]:
                out[k] = c[1]
        return out

    def banco_status(self):
        m = self._banco_meta()
        running = self.banco_running()
        log = []
        if m:
            p = self._bfile('banco-%s.log' % m.get('quando', '')) if m.get('quando') else None
            if not p or not os.path.isfile(p):
                p = self._bfile('banco.out')
            try:
                with open(p, encoding='utf-8', errors='replace') as f:
                    log = [ln[-220:] for ln in f.read().splitlines()[-80:]]
            except OSError:
                pass
            if not running and m.get('rc') is not None and not m.get('copiati'):
                self._banco_keep(m)
        return dict(running=running, modo=(m or {}).get('modo'), piano=(m or {}).get('piano'), rc=None if running or not m else m.get('rc'),
                    quando=(m or {}).get('quando'), log=log, files=self.banco_files(), piani=self.banco_plans(),
                    celle=os.path.isfile(self.banco_cells()) and not running,
                    ask=running and bool(log) and log[-1].startswith('>>>'))

    def _banco_keep(self, m):
        """the run's files also on the SD card (/run goes at a reboot): the newest three runs kept"""
        try:
            m['copiati'] = True
            with open(self._bfile('banco.json'), 'w') as f:
                json.dump(m, f)
            q = m.get('quando', '')
            keep = os.path.join(self.proj_dir, 'banco')
            for n in ('raccolta-banco-%s.json' % q, 'RAPPORTO-BANCO-%s.md' % q, 'banco-%s.log' % q):
                src = self._bfile(n)
                if os.path.isfile(src):
                    with open(src, 'rb') as f:
                        self.writer.write(os.path.join(keep, n), f.read())
            # (0.23.2: the two newest of the others stay - never the run just kept away: a Pi without the internet has
            # no clock to trust, and today's run can bear an earlier time than the three kept before)
            runs = sorted({re.sub(r'^.*?([0-9]{8}-[0-9]{6}).*$', r'\1', n) for n in os.listdir(keep) if BANCO_FILE_RE.match(n)} - {q})
            for old in runs[:-2]:
                for n in os.listdir(keep):
                    if old in n and BANCO_FILE_RE.match(n):
                        self.writer.remove(os.path.join(keep, n))
        except Exception:
            pass

    def start_banco(self, modo, stacca=True, sessioni=0, piano='banco', foglio=False):
        """0.20.3: the banco's explorer: 'matrice' (only the matrix), 'prova' (everything), 'rimetti' (the cells a prova
        took away, back) -> None, or (message, HTTP code). piano: 'banco' (the pages, the grid, the panel along the real
        roads) or 'fm1' (the whole FM-1: the PC explorer's sessions, every situation, from the Pi). foglio (0.46.2):
        only the plan's written sessions - the rows of the sheet of the hand tests"""
        if modo not in ('matrice', 'prova', 'rimetti') or piano not in ('banco', 'fm1'):
            return 'modo sconosciuto', 400
        if not os.path.isfile(BANCO):
            return "l'esploratore del banco non e' installato (aggiorna il Pi)", 404
        plan = os.path.join(os.path.dirname(BANCO), '%s_piano.json' % piano)
        if modo == 'prova' and not os.path.isfile(plan):
            return "il piano %s non c'e' (aggiorna il Pi)" % os.path.basename(plan), 404
        with self.lock:
            if self.banco_running():
                return "l'esploratore del banco sta gia' andando", 409
            if self.proc is not None and self.proc.poll() is None:
                return "l'FM-1 si sta installando: aspetta che finisca", 409
            if (self.update_status() or {}).get('running'):
                return 'il Pi si sta aggiornando', 409
            os.makedirs(self.banco_dir, exist_ok=True)
            cmd = [sys.executable, '-u', BANCO, '--out', self.banco_dir, '--celle', self.banco_cells()]
            if modo == 'matrice':
                cmd.append('--solo-matrice')
            elif modo == 'rimetti':
                cmd.append('--rimetti')
            else:
                cmd += ['--piano', plan]
                if not stacca:
                    cmd.append('--non-staccare')
                if foglio:
                    cmd.append('--foglio')
                if sessioni:
                    cmd += ['--sessioni', str(int(sessioni))]
            with open(self._bfile('banco.json'), 'w') as f:
                json.dump(dict(pid=None, started=time.time(), rc=None, modo=modo, piano=piano), f)
            out = self._bfile('banco.out')
            script = '%s >>%s 2>&1' % (' '.join(shlex.quote(x) for x in cmd), shlex.quote(out))
            with open(out, 'w') as f:
                f.write('%s\n' % ' '.join(cmd))
            started = False
            if SYSTEMD_RUN:
                try:
                    r = subprocess.run([SYSTEMD_RUN, '--unit', 'sagga-banco-%d' % int(time.time()), '--collect', '--quiet',
                                        '/bin/sh', '-c', script], capture_output=True, text=True, timeout=20)
                    started = r.returncode == 0
                except Exception:
                    started = False
            if not started:
                subprocess.Popen(['/bin/sh', '-c', script], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
        return None

    def fm1_key(self):
        """0.23.2: the FM-1 as the kernel has it now - the ALSA clients the installer would ask (their numbers and
        names) and the FM-1's appearance on the USB; None where /proc has no ALSA"""
        key = self.alsa_key()
        if key is None:
            return None
        return (tuple(c for c in key if PROBE_RE.search(c[1])), self.usb_key())

    def probe(self):
        """fm1_install.py --info: the FM-1's identity; never while an install runs. Every question starts a Python,
        makes half a dozen ALSA clients (two looks at the port names, each port of the FM-1 opened) and sends the FM-1
        a SysEx - and RaspiMIDIHub takes its whole matrix down and up again at every ALSA client that comes or goes:
        the notes that sound are cut, the roads are away for a moment. Until 0.21 the question was asked every 5 s
        while the page was open; 0.22: when any ALSA client had changed, and every ten minutes. 0.23.2: only when the
        FM-1 itself has changed (fm1_key: it came, went, restarted; an install ended) - never on a timer, never for
        another device; no FM-1 among ALSA's clients: nobody is asked. One that is there and does not answer (still
        starting) is asked again after 6, 20 and 60 s, then left. Where /proc has no ALSA (not a Pi): every 5 s as
        before"""
        with self.lock:
            if self.busy():
                return self.device
            key, now = self.fm1_key(), time.time()
            if key is None:
                if now - self.device_at < 5:
                    return self.device
            elif key == self.device_key:
                if (self.device is not None or not key[0] or self.retries >= len(PROBE_RETRY)
                        or now - self.device_at < PROBE_RETRY[self.retries]):
                    return self.device
                self.retries += 1
            else:
                self.retries = 0
                if not key[0]:
                    self.device, self.device_at, self.device_key = None, now, key
                    return None
            self.probes += 1
            try:
                r = subprocess.run([sys.executable, INSTALLER, '--info'], capture_output=True, text=True, timeout=20)
                m = IDENT_RE.search(r.stdout or '')
                self.device = (m.group(1), m.group(2), m.group(3).strip()) if m else None
            except Exception:
                self.device = None
            self.device_at = time.time()
            self.device_key = self.fm1_key()                 # (after it: what came and went while it asked is not news)
            return self.device

    def install(self, name):
        path = os.path.join(self.fw_dir, os.path.basename(name))
        if not os.path.isfile(path) or not name.lower().endswith('.fwsc'):
            return 'no such package'
        with self.lock:
            if self.banco_running():
                return "l'esploratore del banco sta usando l'FM-1"
            if self.busy():
                return 'an install is running'
            if (self.update_status() or {}).get('running'):
                return 'the Pi is updating'                  # 0.20.1: the update restarts this page, and the install with it
            self.log = ['install %s' % name]
            self.job, self.result = name, None
            self.proc = subprocess.Popen([sys.executable, '-u', INSTALLER, '--yes', path], stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT, text=True)
            threading.Thread(target=self._reader, args=(self.proc,), daemon=True).start()
        return None

    def _reader(self, proc):
        for line in proc.stdout:
            line = line.replace('\r', '\n').rstrip('\n')
            for part in line.split('\n'):
                if part.strip():
                    self.log.append(part[-200:])
            del self.log[:-400]
        rc = proc.wait()
        self.result = 'ok' if rc == 0 else 'failed %d' % rc
        self.log.append('done: %s' % self.result)
        self.device_at, self.device_key = 0, None           # (the FM-1 has restarted: who is it now?)

    def delete_package(self, name):
        """0.20.1: a package of the library away -> None, or (message, HTTP code)"""
        name = os.path.basename(name or '')
        path = os.path.join(self.fw_dir, name)
        if not name.lower().endswith('.fwsc') or not os.path.isfile(path):
            return 'no such package', 404
        with self.lock:
            if self.busy() and self.job == name:
                return 'si sta installando: aspetta che finisca', 409
            try:
                self.writer.remove(path)
            except OSError as e:
                return 'non riesco a cancellarlo: %s' % e, 500
        return None

    def _upd(self, name):
        return os.path.join(self.upd_dir, name)

    def update_status(self):
        """0.20.1: the last update of the Pi (from its files: this process may be the one the update started), or None"""
        try:
            with open(self._upd('update.log'), encoding='utf-8', errors='replace') as f:
                lines = f.read().splitlines()
        except OSError:
            return None
        try:
            with open(self._upd('update.json')) as f:
                meta = json.load(f)
        except (OSError, ValueError):
            meta = {}
        rc = None
        for ln in reversed(lines[-6:]):
            m = re.match(r'^exit (\d+)$', ln.strip())
            if m:
                rc = int(m.group(1))
                break
        started = meta.get('started', 0)
        return dict(version=meta.get('version', ''), name=meta.get('name', ''), started=started, rc=rc,
                    running=rc is None and time.time() - started < 900, log=[ln[-200:] for ln in lines[-80:]])

    def start_update(self, filename, data, pc=None):
        """0.20.1: a sagga-hub zip -> checked, unpacked, install_hub.sh started in a unit of its own (it restarts this
        service, which would kill a child of ours); returns the version, or raises UpdateError"""
        with self.lock:
            if self.banco_running():
                raise UpdateError("l'esploratore del banco sta andando: aggiorna il Pi quando ha finito", 409)
            if self.busy():
                raise UpdateError("l'FM-1 si sta installando: aggiorna il Pi quando ha finito", 409)
            if (self.update_status() or {}).get('running'):
                raise UpdateError('un aggiornamento è già in corso', 409)
            z, top, ver = check_hub_zip(data)
            os.makedirs(self.upd_dir, exist_ok=True)
            for n in os.listdir(self.upd_dir):                # the stages of the updates before
                if n.startswith('stage-'):
                    shutil.rmtree(self._upd(n), ignore_errors=True)
            stage = tempfile.mkdtemp(prefix='stage-', dir=self.upd_dir)
            try:
                z.extractall(stage)
            except (zipfile.BadZipFile, OSError, RuntimeError) as e:
                shutil.rmtree(stage, ignore_errors=True)
                raise UpdateError('non riesco ad aprirlo: %s' % e, 500)
            pc = pc_enabled() if pc is None else pc
            log = self._upd('update.log')
            with open(log, 'w') as f:
                f.write('update %s from %s (%s)\n' % (ver, os.path.basename(filename or '?'),
                                                       'with the PC port' if pc else '--no-pc: no PC port on this Pi'))
            with open(self._upd('update.json'), 'w') as f:
                json.dump(dict(version=ver, name=os.path.basename(filename or ''), started=time.time()), f)
            script = '{ cd %s && SAGGA_DETACHED=1 sh ./install_hub.sh%s; echo "exit $?"; cd /; rm -rf %s; } >>%s 2>&1' % (
                shlex.quote(os.path.join(stage, top)), '' if pc else ' --no-pc', shlex.quote(stage), shlex.quote(log))
            started = False
            if SYSTEMD_RUN:
                try:
                    r = subprocess.run([SYSTEMD_RUN, '--unit', 'sagga-update-%d' % int(time.time()), '--collect', '--quiet',
                                        '/bin/sh', '-c', script], capture_output=True, text=True, timeout=20)
                    started = r.returncode == 0
                    if not started:
                        with open(log, 'a') as f:
                            f.write('systemd-run: %s\n' % (r.stderr or r.stdout).strip()[-300:])
                except Exception as e:
                    with open(log, 'a') as f:
                        f.write('systemd-run: %s\n' % e)
            if not started:                                     # no systemd here: a session of its own
                subprocess.Popen(['/bin/sh', '-c', script], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
        return ver

    def keeper_status(self):
        """0.20.9: what the keeper of the FM-1's cells did lately, how many it remembers (None: not running)"""
        k = self.keeper
        if k is None:
            return None
        return dict(events=[list(e) for e in k.events[-6:]], cells=len(k.mem), waiting=self.banco_running())

    # 0.33: THE GRID. The bridge writes what it is doing in /run (sagga_grid_bridge.py, write_state) and keeps which USB
    # socket is the left Launchpad's with the projects (grid_sides.json). The page shows both, exchanges the sides,
    # starts the bridge again: what took an SSH session, or the Launchpads' cables exchanged by hand
    def grid_status(self):
        st, sides = None, None
        try:
            with open(os.environ.get('SAGGA_GRID_STATE') or GRID_STATE) as f:
                st = json.load(f)
        except (OSError, ValueError):
            st = None
        try:
            with open(os.path.join(self.proj_dir, GRID_SIDES)) as f:
                sides = json.load(f)
            if not (isinstance(sides, dict) and isinstance(sides.get('left'), str) and isinstance(sides.get('right'), str)):
                sides = None
        except (OSError, ValueError):
            sides = None
        alive = False
        if isinstance(st, dict) and isinstance(st.get('pid'), int):
            try:
                os.kill(st['pid'], 0)
                alive = True
            except OSError:
                alive = False
        return dict(mode=(st or {}).get('mode') if alive else None, alive=alive, since=(st or {}).get('since') if alive else None,
                    sides=sides, pilota=(st or {}).get('pilota') if alive else None,
                    giardino=(st or {}).get('giardino') if alive else None)

    grid_run = None                                         # (a test's: what runs systemctl)

    def grid_restart(self, run=None):
        """-> None, or (what went wrong, the HTTP code)"""
        if self.banco_running():
            return ("l'esploratore del banco sta usando il grid: aspetta che finisca", 409)
        try:
            (run or self.grid_run or (lambda cmd: subprocess.run(cmd, check=True, capture_output=True, timeout=30)))(['systemctl', 'restart', GRID_SERVICE])
        except Exception as e:
            return ('il bridge del grid non riparte (%s: %s)' % (type(e).__name__, e), 500)
        return None

    def grid_swap(self, run=None):
        """left and right exchanged in the file the bridge reads, and the bridge started again with it"""
        st = self.grid_status()
        if not st['sides']:
            return ('il Pi non sa ancora in quali prese USB sono i Launchpad: attaccali tutti e due e aspetta che il grid si accenda', 409)
        if self.banco_running():
            return ("l'esploratore del banco sta usando il grid: aspetta che finisca", 409)
        new = dict(left=st['sides']['right'], right=st['sides']['left'])
        try:
            BootWriter(self.proj_dir).write(os.path.join(self.proj_dir, GRID_SIDES), (json.dumps(new) + '\n').encode())
        except Exception as e:
            return ('non riesco a scrivere i lati del grid (%s: %s)' % (type(e).__name__, e), 500)
        return self.grid_restart(run)

    # 0.34.2: THE TABLET'S PAGES. The SAGGA pages of RaspiMIDIHub are drawn WIDE (a tablet held sideways: twelve cells a
    # row, the page in sight) or TALL (four a row, as they were until 0.34.1: a phone held upright). A page is drawn when
    # RaspiMIDIHub starts, from the word in pagine.txt with the projects (no file: wide). The page writes the word and
    # starts RaspiMIDIHub again; the cells, their numbers and what the hub keeps of them are the same either way
    def pages_status(self):
        try:
            with open(os.path.join(self.proj_dir, PAGES_FILE)) as f:
                return PAGES_WORDS.get(f.read(40).strip().lower(), 'larghe')
        except (OSError, ValueError):
            return 'larghe'

    pages_run = None                                        # (a test's: what runs systemctl)

    def pages_set(self, word, run=None):
        """-> (None, True: RaspiMIDIHub starts again - False: the pages were so already), or ((what went wrong, the HTTP
        code), False)"""
        if word not in ('larghe', 'strette'):
            return ('larghe o strette', 400), False
        if self.banco_running():
            return ("l'esploratore del banco sta usando le pagine: aspetta che finisca", 409), False
        if self.busy():
            return ("l'FM-1 si sta installando: cambia le pagine quando ha finito", 409), False
        if (self.update_status() or {}).get('running'):
            return ('un aggiornamento del Pi è in corso: cambia le pagine quando ha finito', 409), False
        if word == self.pages_status():
            return None, False
        try:
            BootWriter(self.proj_dir).write(os.path.join(self.proj_dir, PAGES_FILE), (word + '\n').encode())
        except Exception as e:
            return ('non riesco a scrivere la scelta (%s: %s)' % (type(e).__name__, e), 500), False
        try:                                                # (--no-block: the answer goes back at once, the hub takes its seconds)
            (run or self.pages_run or (lambda cmd: subprocess.run(cmd, check=True, capture_output=True, timeout=30)))(
                ['systemctl', '--no-block', 'restart', HUB_SERVICE])
        except Exception as e:
            return ('la scelta è scritta, ma RaspiMIDIHub non riparte da qui (%s: %s): spegni e riaccendi il Pi' % (type(e).__name__, e), 500), False
        return None, True

    # 0.42: THE PILOT. The grid's bridge leads the form of a piece on the FM-1 (sagga_pilota.py: HUMUS's arc of sections)
    # when pilota.txt with the projects says "acceso". The page writes the word and starts the bridge again (the bridge
    # loads the pilot when it starts); what the pilot is doing comes with the bridge's state (grid_status: pilota)
    def pilot_status(self):
        try:
            with open(os.path.join(self.proj_dir, PILOT_FILE), encoding='utf-8') as f:
                return f.read(40).strip().lower() in PILOT_ON
        except (OSError, ValueError):
            return False

    def pilot_set(self, word, run=None):
        """-> (None, True: the bridge starts again - False: the pilot was so already), or ((what went wrong, the HTTP
        code), False)"""
        if word not in ('acceso', 'spento'):
            return ('acceso o spento', 400), False
        if self.banco_running():
            return ("l'esploratore del banco sta usando il grid: aspetta che finisca", 409), False
        if (word == 'acceso') == self.pilot_status():
            return None, False
        try:
            BootWriter(self.proj_dir).write(os.path.join(self.proj_dir, PILOT_FILE), (word + '\n').encode())
        except Exception as e:
            return ('non riesco a scrivere la scelta (%s: %s)' % (type(e).__name__, e), 500), False
        err = self.grid_restart(run)
        if err:
            return ('la scelta è scritta, ma ' + err[0] + ': riavvia il grid', err[1]), False
        return None, True

    # THE GARDEN (0.43; 0.44: the humus of the set). It grows on SAGGA's tracks (sagga_giardino.py) when giardino.txt
    # with the projects says "acceso": the page writes the word and starts the bridge again, as for the pilot; what the
    # garden does comes with the bridge's state; what the page asks it (keep what a track plays, keep or throw away a
    # seed, a new set, recycle or not) goes in a file of the bridge's control folder, which the bridge takes in twice
    # a second
    def garden_status(self):
        try:
            with open(os.path.join(self.proj_dir, GARDEN_FILE), encoding='utf-8') as f:
                return f.read(40).strip().lower() in PILOT_ON
        except (OSError, ValueError):
            return False

    def garden_set(self, word, run=None):
        """-> (None, True: the bridge starts again - False: it was so already), or ((what went wrong, code), False)"""
        if word not in ('acceso', 'spento'):
            return ('acceso o spento', 400), False
        if self.banco_running():
            return ("l'esploratore del banco sta usando il grid: aspetta che finisca", 409), False
        if (word == 'acceso') == self.garden_status():
            return None, False
        try:
            BootWriter(self.proj_dir).write(os.path.join(self.proj_dir, GARDEN_FILE), (word + '\n').encode())
        except Exception as e:
            return ('non riesco a scrivere la scelta (%s: %s)' % (type(e).__name__, e), 500), False
        err = self.grid_restart(run)
        if err:
            return ('la scelta è scritta, ma ' + err[0] + ': riavvia il grid', err[1]), False
        return None, True

    def garden_setting(self, key, value=None):
        """one of the garden's settings (0.45: or a dict of them) written into giardino.json with the projects (what else
        the file says is kept) -> None, or (what went wrong, code)"""
        new = dict(key) if isinstance(key, dict) else {key: value}
        path = os.path.join(self.proj_dir, GARDEN_SETTINGS)
        try:
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
            if not isinstance(d, dict):
                d = {}
        except (OSError, ValueError):
            d = {}
        if all(d.get(k) == v for k, v in new.items()):
            return None
        d.update(new)
        try:
            BootWriter(self.proj_dir).write(path, (json.dumps(d, indent=1, sort_keys=True) + '\n').encode())
        except Exception as e:
            return ('non riesco a scrivere la scelta (%s: %s)' % (type(e).__name__, e), 500)
        return None

    def garden_cmd(self, cmd):
        """a request for the garden -> None, or (what went wrong, code)"""
        if not isinstance(cmd, dict):
            return ('una richiesta del giardino', 400)
        c = cmd.get('cmd')
        ok = {'raccogli': lambda: isinstance(cmd.get('traccia'), int) and not isinstance(cmd.get('traccia'), bool) and 1 <= cmd['traccia'] <= 12,
              'proteggi': lambda: isinstance(cmd.get('seme'), str) and isinstance(cmd.get('on', True), bool),
              'elimina': lambda: isinstance(cmd.get('seme'), str),
              'set_nuovo': lambda: True,
              'ricicla': lambda: isinstance(cmd.get('on'), bool),
              # 0.45: the climate, played from the page - some of the sliders, each a number 0..1
              'clima': lambda: any(k in cmd for k in GARDEN_CLIMATE) and all(
                  isinstance(cmd[k], (int, float)) and not isinstance(cmd[k], bool) and 0 <= cmd[k] <= 1 for k in GARDEN_CLIMATE if k in cmd)}
        if c not in ok or not ok[c]():
            return ('richiesta sconosciuta', 400)
        g = self.grid_status()
        if not g['alive'] or not g.get('giardino') or not g['giardino'].get('on'):
            return ('il giardino non gira', 409)
        if c == 'ricicla':                                   # 0.44: a setting - kept in giardino.json for the next start too
            err = self.garden_setting('ricicla', 1 if cmd['on'] else 0)
            if err:
                return err
        if c == 'clima':                                     # 0.45: the same - the climate is as it was left at the next start
            err = self.garden_setting({k: round(float(cmd[k]), 2) for k in GARDEN_CLIMATE if k in cmd})
            if err:
                return err
        folder = os.environ.get('SAGGA_CONTROL') or CONTROL_DIR
        try:
            os.makedirs(folder, exist_ok=True)
            tmp = os.path.join(folder, GARDEN_CMD + '.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump({k: cmd[k] for k in ('cmd', 'traccia', 'seme', 'on') + GARDEN_CLIMATE if k in cmd}, f)
            os.replace(tmp, os.path.join(folder, GARDEN_CMD))
        except OSError as e:
            return ('non riesco a chiederlo (%s)' % e, 500)
        return None

    def snapshot(self):
        return dict(packages=self.packages(), projects=self.projects(), busy=self.busy(), job=self.job,
                    result=self.result, log=self.log[-60:], device=self.device if self.watched else self.probe(), version=hub_version(),
                    update=self.update_status(), banco=self.banco_status(), celle=self.keeper_status(), grid=self.grid_status(),
                    pagine=self.pages_status(), pilota=self.pilot_status(), giardino=self.garden_status())


def watch_fm1(state, period=2.0, sleep=time.sleep):
    """0.23.2: the FM-1 is asked who it is when it comes (State.probe: only when fm1_key has changed), by this thread -
    not when somebody opens the page. Until now the first look at the page after the Pi started asked it, in the middle
    of a set too: half a dozen ALSA clients, RaspiMIDIHub's matrix down and up again. A look at /proc and at sysfs
    every two seconds costs nothing and makes no client"""
    while True:
        try:
            state.probe()
        except Exception as e:                              # (never the page's service down for this)
            print('watch_fm1: %s' % e, file=sys.stderr, flush=True)
        sleep(period)


PAGE = r'''<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SAGGA HUB</title><style>
body{font:16px/1.4 system-ui,sans-serif;margin:0;background:#111;color:#eee}header{background:#222;padding:12px 16px;font-weight:700;letter-spacing:.08em}
main{padding:12px 16px;max-width:720px;margin:auto}h2{font-size:14px;letter-spacing:.1em;color:#9cf;margin:20px 0 8px}
.row{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid #333}
button{background:#2a6;color:#fff;border:0;border-radius:6px;padding:8px 14px;font-size:15px}button[disabled]{background:#444}
.dev{background:#1a2a3a;border-radius:8px;padding:10px 12px}.mono{font-family:ui-monospace,monospace;font-size:13px;overflow-wrap:anywhere;min-width:0}
pre{background:#000;color:#9f9;padding:10px;border-radius:8px;max-height:260px;overflow:auto;font-size:12px}small{color:#999}
input[type=file]{color:#ccc}a{color:#9cf}button.del{background:#833}header small{color:#9cf;font-weight:400;margin-left:6px}</style></head><body>
<header>SAGGA HUB<small id="ver"></small></header><main>
<h2>FM-1</h2><div class="dev" id="dev">...</div>
<h2>IL GRID</h2><div class="dev" id="gst">...</div>
<div class="row"><button class="sec" onclick="grid('scambia')">Scambia sinistro e destro</button><button class="sec" onclick="grid('riavvia')">Riavvia il grid</button><small id="gm"></small></div>
<small>Il Launchpad di sinistra &egrave; quello attaccato alla <b>presa USB</b> che il Pi ricorda come sinistra: non conta pi&ugrave; l'ordine in cui li attacchi o li trova all'accensione. Se sono al contrario, <b>Scambia</b> (una volta: resta cos&igrave;). Se sposti un cavo in un'altra presa, il Launchpad che non hai mosso tiene il suo lato.</small>
<h2>IL PILOTA</h2><div class="dev" id="ilst">...</div>
<div class="row"><button class="sec" onclick="pilota('acceso')">Acceso</button><button class="sec" onclick="pilota('spento')">Spento</button><small id="ilm"></small></div>
<small>Il pilota guida la forma del brano da solo, frase dopo frase, per i minuti che scegli: ESSENZIALE, PIENO, RESPIRO, TENSIONE e alla fine FINE, dove il brano si ferma. Dalla 0.44 lo fa con le <b>mosse del viaggio</b> dell'FM-1 (chi suona, FILL, RISER, DROP, l'energia): le vedi in coda, entrano al confine di frase, INDIETRO le toglie e SALVA VIAGGIO le tiene; non c'&egrave; pi&ugrave; REMOTE da impostare. Serve l'FM-1 <b>0.44</b>. Quando ha finito (dopo il FINE, o se lo spegni) ti <b>restituisce l'energia</b> che avevi: serve l'FM-1 <b>0.46.1</b>. <b>Acceso</b> qui lo carica nel bridge del grid; poi si comanda dal grid: vista <b>REGIA</b> (il tasto 5, quello di PERF: PERF, SONG, MOSSE, REGIA), prima riga &mdash; tasto 1 parte / si ferma, 2-7 i minuti (5, 10, 15, 20, 30, 60), 9-13 una sezione alla frase dopo. Quando cambi, il grid si spegne un paio di secondi e riparte.</small>
<h2>IL GIARDINO</h2><div class="dev" id="gdst">...</div>
<div class="row"><button class="sec" onclick="giardino('acceso')">Acceso</button><button class="sec" onclick="giardino('spento')">Spento</button><button class="sec" onclick="gcmd({cmd:'set_nuovo'},'Set nuovo? Nell\'humus restano solo i semi conservati.')">Set nuovo</button><small id="gdm"></small></div>
<div id="gdc" style="display:none"></div><div id="gdv"></div><div id="gdh"></div>
<small>Il giardino vive di quello che <b>finisce nel tuo set</b>. Ogni pattern che ha suonato e poi &egrave; finito (ne hai messo un altro, la traccia &egrave; uscita, ci hai scritto sopra) diventa un <b>seme</b> dell'humus, cos&igrave; com'era. Sulle tracce che gli dai, da quei semi e da quello che la traccia suona nasce un pattern nuovo: arriva come <b>proposta</b> in un pattern libero della traccia, mai sopra i tuoi, ed entra al confine di frase con una mossa del viaggio. Quindi lo vedi in coda, INDIETRO lo toglie e SALVA VIAGGIO lo tiene nella canzone. Una traccia ha <b>otto pattern</b>. Quando sono tutti presi, il pattern nuovo prende il posto di <b>uno del giardino</b>, quello che non si sente da pi&ugrave; tempo: mai uno tuo, mai uno che suona o che aspetta in coda, mai uno che una scena usa, mai uno delle ultime frasi (quante, lo dice il cursore <b>Memoria</b>). La scia dell'FM-1 dimentica le frasi che lo avevano, quindi INDIETRO e SALVA VIAGGIO restano quello che hai sentito. Quello che viene sostituito resta un seme dell'humus. Con Memoria al massimo il giardino non scrive mai sopra un pattern che ha suonato: a traccia piena fa <b>tornare</b> quelli che la traccia ha, e la serata resta tutta nel progetto (era cos&igrave; fino alla 0.45). Per la Memoria serve l'FM-1 <b>0.46</b>. Sul grid: vista <b>REGIA</b>, <b>seconda riga</b> &mdash; tasti 1-12 le tracce (accesa: &egrave; del giardino; lampeggia: sta per arrivare un pattern), 13 AUTOSEMINA, 14 VENTO (spento: tornano uguali), 15 GELA, 16 FINE (dalla 0.46.1, <b>con il pilota acceso &egrave; il FINE del pilota</b>: chiude il brano, e il giardino resta fermo finch&eacute; &egrave; finito). Se lanci tu un pattern su una traccia del giardino, resta per una vita; se la cambi a mano, il giardino se ne va da l&igrave;. <b>Raccogli</b> tiene il pattern che la traccia suona: seme conservato, e se &egrave; del giardino diventa tuo. Serve l'FM-1 <b>0.44</b>. Quando accendi o spegni, il grid si spegne un paio di secondi e riparte. Dalla <b>0.46.1</b>, se il grid riparte (Riavvia il grid, un Launchpad staccato, il pilota acceso o spento) il giardino <b>ritrova da solo</b> le sue tracce e le sue regole; se lo spegni qui e lo riaccendi riparte senza tracce. <b>L'humus resta finch&eacute; non premi Set nuovo</b>, anche se spegni il Pi (fino alla 0.46.0 dopo sei ore, o a ogni accensione, cominciava un set nuovo da solo): tiene al massimo 256 semi, e i pi&ugrave; vecchi non conservati lasciano il posto ai nuovi.</small>
<small>Dalla <b>0.45</b> il vento non tocca pi&ugrave; i <b>colpi portanti</b> di un pattern (quelli forti sul battere e in levare), ogni traccia tiene la <b>sua linea</b> (un seme di un'altra traccia entra solo se fa lo stesso mestiere: Innesto), al confine cambiano al massimo due tracce insieme, e un figlio che rimandi indietro con INDIETRO non torna pi&ugrave;. E una voce ha una <b>vita con una forma</b>: entra <b>piccola</b> (pochi colpi, piano, scura) e cresce, fiorisce, <b>appassisce</b> nell'ultima frase, esce e <b>riposa</b> qualche frase; poi entra la successiva. Come, lo dice il ruolo: cassa e bassi (<b>terra</b>) e rullante (<b>ossa</b>) non riposano e restano interi; hat e percussioni (<b>erba</b>) riposano poco; lead, arpeggi, voci e stab (<b>fiori</b>) nascono e muoiono; i pad (<b>aria</b>) vengono piano. Una voce che riposa non la riportano dentro n&eacute; il PIENO n&eacute; le sezioni del pilota: la sveglia il giardino, o tu (la fai entrare, il tuo DROP, togli il mute). Non riposa mai l'ultima voce di un gruppo (batteria, bassi, melodia). Con l'energia bassa le voci che entrano in alto nella scala del genere dormono di pi&ugrave;. Finch&eacute; c'&egrave; un tuo <b>solo</b> il giardino non fa entrare niente da s&eacute;. E <b>niente resta appeso</b>: se spegni il giardino o riavvii il grid, entro una frase le voci piccole tornano a voce piena e chi riposava rientra da solo. Su una traccia <b>vuota</b>, se l'humus non ha niente, il giardino chiede a SAGGA la <b>proposta del genere</b> per quel ruolo: dagli le tracce in un progetto vuoto e il brano nasce dal silenzio, due voci alla volta, dal basso della scala. I cursori del <b>clima</b> valgono subito e restano salvati: <b>Riposo</b> a zero = nessuno riposa; <b>Respiro</b> a zero = le voci entrano ed escono intere. Per la vita delle voci serve l'FM-1 <b>0.45</b> (con la 0.44 il giardino lavora senza).</small>
<h2>LE PAGINE DEL TABLET</h2><div class="dev" id="pst">...</div>
<div class="row"><button class="sec" onclick="pagine('larghe')">Larghe</button><button class="sec" onclick="pagine('strette')">Strette</button><small id="pm"></small></div>
<small>Le pagine SAGGA dentro RaspiMIDIHub (Live, Remote, Motori, Mod, Break, Mutes). <b>Larghe</b>: per il tablet di traverso, dodici celle per riga, la pagina quasi tutta in vista. <b>Strette</b>: quattro celle per riga, com'erano fino alla 0.34.1, per un telefono in piedi. Le celle e i loro collegamenti sono gli stessi: cambia solo dove stanno. Quando cambi, <b>RaspiMIDIHub riparte</b>: per una decina di secondi il MIDI che passa dal Pi si ferma e le sue pagine spariscono. Non farlo mentre suoni; se hai cambiato la matrice e non l'hai salvata, salvala prima.</small>
<h2>FIRMWARE</h2><div id="pk"></div>
<form id="up" method="post" action="/api/upload" enctype="multipart/form-data" class="row"><input type="file" name="f" accept=".fwsc" required><button>Carica</button></form>
<h2>INSTALLAZIONE</h2><pre id="log"></pre>
<h2>AGGIORNA IL PI</h2><div id="ust"></div>
<div class="row" style="flex-wrap:wrap"><input type="file" id="hz" accept=".zip"><button id="ub" onclick="upd()">Aggiorna il Pi</button><small id="um"></small></div>
<small>Uno zip <b>sagga-hub-X.zip</b>, di quelli che prepara Claude: il Pi lo controlla, lo installa da solo (install_hub.sh, come da SSH) e riavvia le sue pagine; questa sparisce per qualche secondo e torna con la versione nuova in alto. Lo pu&ograve; fare chi &egrave; sulla rete del Pi: la password del WiFi &egrave; la chiave.</small>
<pre id="ulog" style="display:none"></pre>
<h2>ESPLORATORE DEL BANCO</h2><div id="bst"></div>
<div class="row"><button id="bm" onclick="banco('matrice')">Controlla la matrice</button><button id="bp" onclick="banco('prova')">Avvia la prova</button>
<select id="bk"><option value="banco">il banco: pagine, grid, pannello</option><option value="fm1">l'FM-1 completo: ogni situazione</option></select>
<select id="bn"><option value="0">tutte le sessioni</option><option value="f">solo le righe del foglio</option><option value="4">4 sessioni (una prova corta)</option></select>
<label><input type="checkbox" id="bs" checked> <small>stacca i synth</small></label><button id="br" class="del" style="display:none" onclick="banco('rimetti')">Rimetti le celle</button></div>
<small>Il grid &egrave; spento o fa cose strane? <b>Controlla la matrice</b> dice cosa non va e, se il bridge del grid &egrave; fermo, lo fa ripartire.</small>
<div class="dev" id="bsel" style="display:none"><b>Sull'FM-1: premi SEL per dire s&igrave;</b> <small>(20 secondi; un altro tasto = no)</small></div>
<pre id="blog" style="display:none"></pre><div id="bf"></div>
<small id="bri"></small>
<small><b>Il banco</b>: l'FM-1 (SAGGA SEQ 0.20.3), il Pi e il grid insieme, per le strade vere: le sei pagine SAGGA premute dentro RaspiMIDIHub, il bridge del grid con due Launchpad finti, il pannello dell'FM-1 con il suo test. Prima controlla la matrice; durante la prova le celle fra l'FM-1 e i synth sono staccate (i synth tacciono) e tornano alla fine; l'FM-1 si riavvia a ogni sessione, non toccarlo. Alla fine il tuo progetto torna in memoria (sull'FM-1: IMPORTED, SAVE per tenerlo). <b>L'FM-1 completo</b>: l'esploratore dal PC, fatto dal Pi: ogni situazione, 60 gesti a sessione sul pannello, il tablet e il grid come eventi del test. Mandami la <b>raccolta-banco</b>: la confronto con il simulatore.<br><b>Le righe del foglio</b> (dalla 0.46.2): le due prove cominciano con le prove a mano del foglio che una macchina pu&ograve; fare da sola. Nell'FM-1 completo ci sono quelle del pannello, del grid e del tablet; nel banco quelle del pilota e del giardino, che girano dentro la prova in una cartella a parte (il tuo humus e i tuoi cursori non vengono toccati). Alla fine di ogni sessione il log dice riga per riga <b>a posto</b>, <b>NON a posto</b> (con quello che ha visto) o <b>non fatta</b>; il <b>RAPPORTO</b> le ha tutte in una tabella, con quello che di ogni riga resta a te (come suona, i Launchpad veri). <b>Solo le righe del foglio</b> fa quelle sessioni e basta.</small>
<h2>LE CELLE DELL'FM-1</h2><div id="kc"></div>
<small>RaspiMIDIHub perde le celle dell'FM-1 se fa il suo salvataggio automatico mentre l'FM-1 &egrave; spento o si riavvia. Il Pi le ricorda e, quando l'FM-1 torna, rimette quelle che mancano (con i loro filtri). Una cella che togli con l'FM-1 acceso resta tolta; con l'FM-1 spento torna. Una pagina SAGGA aggiunta in RaspiMIDIHub viene collegata alla porta 2 dell'FM-1 da sola, una volta (con USB PORTS 2).</small>
<h2>PROGETTI</h2><div id="pr"></div>
<div class="row" style="flex-wrap:wrap"><input id="np" placeholder="nome del progetto" size="18"><button onclick="newp()">Nuovo</button><button class="sec" onclick="recv()">Ricevi dall'FM-1</button><small id="npm"></small></div>
<small>Nuovo: un progetto vuoto nella libreria, che si apre nell'editor. Ricevi: il progetto che l'FM-1 ha adesso (fermo), con quel nome. Dall'editor: <b>Manda all'FM-1</b>.</small>
<form method="post" action="/api/upload" enctype="multipart/form-data" class="row"><span><small>un .sgq (torna nella libreria) o un .mid (diventa un progetto di tracce TAPE)</small></span><input type="file" name="f" accept=".sgq,.mid,.midi" required><button>Carica</button></form>
<h2>DA ABLETON</h2>
<form method="post" action="/api/ableton" enctype="multipart/form-data" class="row" style="flex-wrap:wrap"><input name="nome" placeholder="nome del progetto" size="16" required><input type="file" name="f" accept=".mid,.midi" multiple required><label><small>BPM</small> <input name="bpm" size="5" placeholder="dai clip"></label><button>Fai il progetto</button></form>
<small>I clip MIDI esportati da Ableton (tasto destro sul clip, <b>Export MIDI Clip</b>), anche tutti insieme: diventano un progetto <b>a passi</b> nella libreria, una traccia per parte, un pattern per clip; la scena N suona il clip N di ogni parte. Il nome del file dice la parte e il pattern: <b>A-basso-2.mid</b> &egrave; il basso, pattern 2. Un clip di tutta la batteria (drums, batteria, beat) si divide da solo. Lo swing del clip resta (il NUDGE dei passi). Dalla 0.34 le tracce sono nell'ordine del set dell'FM-1: le batterie da 1 a 5, i bassi su 6 e 7, poi il resto; i canali sono quelli di prima. Le parti con la loro traccia, la macchina che le suona e il canale MIDI (cambialo e salva):</small>
<div id="abl"></div>
<div class="row"><label><small>nota M8 (N)</small> <input id="abln" type="number" min="0" max="127" style="width:5em" placeholder="vuota" oninput="ablnote()"></label><small id="ablnn"></small></div>
<small>La <b>nota M8</b> &egrave; il numero della nota che l'M8 chiama C-4: l&igrave; suona i campioni alla loro altezza (la prova per trovarla &egrave; nel manuale, &laquo;La nota giusta&raquo;). Con N, le batterie che vanno a un M8 (canali 1-7 e 13-16) arrivano su N: la nota pi&ugrave; usata di ogni parte diventa N, le altre si spostano con lei, e la PEN della traccia &egrave; N. Vuota: le note del clip.</small>
<div class="row"><button onclick="ablsave()">Salva canali e nota</button><small id="ablm"></small></div>
<h2>BREAK IN SLICE</h2>
<form method="post" action="/api/slice" enctype="multipart/form-data" class="row" style="flex-wrap:wrap"><input type="file" name="f" accept=".wav" required>
<label><small>slice</small> <select name="slices"><option>8</option><option selected>16</option><option>32</option></select></label>
<label><small>BPM</small> <input name="bpm" size="5" placeholder="auto"></label><label><small>battute</small> <input name="bars" size="3" placeholder="auto"></label>
<label><small>prima nota</small> <input name="pen" size="3" value="36"></label><button>Taglia</button></form>
<small>Un loop di batteria in WAV: trovo inizio, battute e tempo, taglio sulla griglia spostando ogni taglio sul colpo vicino. Torna uno zip: le slice (01.wav ...), il loop con i cue, un .sfz per sfizz / Zynthian (dalla prima nota in su, una alla volta) e LEGGIMI.txt con cosa impostare sull'FM-1 (una traccia DRUM, la PEN = la prima slice: le slice sono le note da lì in su).</small>
<h2>PATTERN SUL PI</h2><div class="row"><select id="pg" onchange="pats()"></select><small id="pn"></small></div><div id="pl"></div>
<small>Sull'FM-1: SEQ + ALG oltre l'ultima variazione arriva a queste, BEAT le carica; SEQ + SAVE ci aggiunge il pattern della traccia.</small>
<h2>PROGRESSIONI SUL PI</h2><div class="row"><select id="qg" onchange="progs()"></select><select id="qm" onchange="progs()"></select><small id="qn"></small></div><div id="ql"></div>
<div class="row"><select id="am"></select><input id="ac" placeholder="i bVI bVII i  (ii7:8 V7:8 Imaj7^1 ...)" style="flex:1"><button onclick="padd()">Aggiungi</button></div>
<small>Accordi sopra la tonica: I bII II bIII III IV #IV V bVI VI bVII VII, minuscolo = minore; poi la forma (7 maj7 9 sus2 o ...), :N la durata in sedicesimi, ^N quanti sedicesimi in anticipo. Sull'FM-1: SEQ 4 K2 oltre le progressioni del genere arriva a queste (le pi&ugrave; simili prima, del MOOD scelto); SEQ + SAVE su SEQ 4 / SEQ 8 ci aggiunge la progressione.</small>
</main><script>
const h=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let PIANI={};
async function tick(){let s;try{s=await (await fetch('/api/state')).json();}catch(e){document.getElementById('dev').innerHTML='<small>il Pi non risponde (le sue pagine si stanno riavviando?)</small>';return;}
document.getElementById('ver').textContent=s.version||'';
const g=s.grid||{};document.getElementById('gst').innerHTML=!g.alive?'<b>il bridge del grid non gira</b> <small>(Riavvia il grid; se non basta: Controlla la matrice, pi&ugrave; sotto)</small>':g.mode=='grid'?'<b>il grid funziona</b>'+(g.sides?` <small>sinistro: presa USB ${h(g.sides.left)} &middot; destro: presa USB ${h(g.sides.right)}</small>`:' <small>(prese USB non riconosciute: vale l\'ordine in cui il Pi li trova)</small>'):g.mode=='headless'?'<b>senza grid</b> <small>il Pi non vede due Launchpad: controlla i cavi (appena li vede tutti e due il grid si accende da solo)</small>':`<small>${h(g.mode||'?')}</small>`;
const REFUSED=w=>w=='regista'?'<b>spento</b> <small>nel bridge del grid c\'&egrave; un altro regista (HUMUS REGISTA?): toglilo con il suo <span class="mono">sudo sh disinstalla.sh</span>, poi Riavvia il grid</small>':w=='file'?'<b>spento</b> <small>sul Pi manca un suo file: aggiorna il Pi</small>':`<b>non parte</b> <small>${h(String(w))} &middot; Riavvia il grid</small>`;
{const gp=g.pilota;document.getElementById('ilst').innerHTML=!s.pilota?'<b>spento</b> <small>il bridge del grid non lo carica</small>':!g.alive?'<b>acceso</b> <small>(il bridge del grid non gira)</small>':!gp?'<b>acceso</b> <small>il bridge del grid non l\'ha ancora caricato: Riavvia il grid</small>':gp.refused?REFUSED(gp.refused):gp.error?`<b>fermo per un errore</b> <small>${h(gp.error)} &middot; Riavvia il grid</small>`:gp.old_fm1?'<b>fermo</b> <small><b>l\'FM-1 &egrave; prima della 0.44: aggiornalo</b> (il pilota guida con le mosse del viaggio, che l\'FM-1 conosce dalla 0.44)</small>':gp.on?`<b>${gp.armed?'parte alla prossima frase':gp.playing?'guida':'aspetta PLAY'}</b> <small>${gp.minutes} minuti &middot; frase ${gp.phrase} di ${gp.phrases}${gp.section?' &middot; '+h(gp.section):''}${gp.coming&&gp.coming!=gp.section?' &rarr; '+h(gp.coming):''}</small>`:`<b>pronto</b> <small>${gp.minutes} minuti &middot; sul grid: vista REGIA, tasto 1 della prima riga${gp.section?' &middot; ora '+h(gp.section):''}</small>`;}
{const gd=g.giardino,ok=gd&&!gd.error&&!gd.refused,gt=ok?(gd.tracks||[]):[],RK=!!(ok&&gd.rules),R=n=>RK&&gd.rules.includes(n);
const WAIT={leggo:'legge quello che suona',humus:'aspetta che qualcosa finisca: l\'humus non ha ancora niente per questa traccia',posto:'nessun posto libero per ora: la voce che c\'&egrave; resta finch&eacute; un pattern vecchio del giardino lascia il suo',fm1:'l\'FM-1 non l\'ha preso: riprova alla prossima frase',energia:'aspetta l\'energia: il suo ruolo entra pi&ugrave; in alto nella scala del genere',turno:'aspetta il suo turno: due proposte alla volta',proposta:'SAGGA non ha una proposta per questo ruolo, o la traccia non ha un pattern vuoto',solo:'aspetta: c\'&egrave; un solo (o un BREAK), e finch&eacute; dura non entra niente da s&eacute;',sezione:'aspetta: l\'FM-1 non la fa entrare adesso (una sezione del pilota tiene fuori il suo gruppo)'};
const HABIT={terra:'terra',ossa:'ossa',erba:'erba',fiori:'fiori',aria:'aria'},PHASE={cresce:'cresce',fiorisce:'fiorisce',appassisce:'appassisce'};
const CLIMA=[['acqua','Acqua','quanto vive una voce'],['vento','Vento','quanto un figlio cambia dai genitori'],['incrocio','Incrocio','quanto spesso ha due genitori'],['innesto','Innesto','semi di un\'altra traccia che fa lo stesso mestiere'],['riposo','Riposo','quanto riposano le voci tra una vita e l\'altra'],['respiro','Respiro','quanto piccola nasce una voce, e quanto appassisce'],['memoria','Memoria','quante frasi del viaggio restano intere quando una traccia piena riceve un pattern nuovo (al massimo: tutte)']];
const ORIG={finito:'sostituito',uscito:'uscito',riscritto:'riscritto',giardino:'voce del giardino',raccolto:'raccolto'};
document.getElementById('gdst').innerHTML=!s.giardino?'<b>spento</b> <small>il bridge del grid non lo carica</small>':!g.alive?'<b>acceso</b> <small>(il bridge del grid non gira)</small>':!gd?'<b>acceso</b> <small>il bridge del grid non l\'ha ancora caricato: Riavvia il grid</small>':gd.refused?REFUSED(gd.refused):gd.error?`<b>fermo</b> <small>${h(gd.error)} &middot; Riavvia il grid</small>`:gd.old_fm1?'<b>fermo</b> <small><b>l\'FM-1 &egrave; prima della 0.44: aggiornalo</b> (il giardino deve leggere i tuoi pattern e proporre i suoi: l\'FM-1 lo sa fare dalla 0.44)</small>':`<b>${gd.chiusura?'fermo':gd.playing?'cresce':'aspetta PLAY'}</b> <small>${gd.chiusura?'il FINE del pilota '+(gd.chiusura==2?'suona':'arriva')+': non nasce niente finch&eacute; il brano &egrave; finito &middot; ':''}${gt.length?'sulle tracce '+gt.map(x=>'T'+(x.t+1)).join(' '):'nessuna traccia: accendile dalla vista REGIA, seconda riga'}${RK&&!R(12)?' &middot; autosemina spenta':''}${RK&&!R(13)?' &middot; senza vento':''}${R(14)?' &middot; gelato':''}${R(15)?(gd.finita?' &middot; finito':' &middot; FINE'):''}</small>`;
{const gc=document.getElementById('gdc'),cl=ok&&gd.clima;gc.style.display=cl?'':'none';
if(cl){if(!gc.dataset.made){gc.dataset.made='1';gc.innerHTML='<div class="dev"><b>il clima</b> <small id="gdcv"></small></div>'+CLIMA.map(c=>`<div class="row"><label style="min-width:6em"><b>${c[1]}</b></label><input type="range" min="0" max="100" step="5" id="gc_${c[0]}" onchange="gcmd({cmd:'clima',${c[0]}:this.value/100})"> <small id="gcn_${c[0]}"></small> <small>${c[2]}</small></div>`).join('');}
for(const c of CLIMA){const e=document.getElementById('gc_'+c[0]),v=Math.round(100*(cl[c[0]]||0));if(document.activeElement!==e)e.value=v;document.getElementById('gcn_'+c[0]).textContent=v+'%';}
const mm=gd.memoria||{},pb=gd.phrase_bars||0;
document.getElementById('gcn_memoria').textContent=mm.frasi==null?'tutto':mm.frasi+' frasi'+(pb?' ('+mm.frasi*pb+' battute)':'');
document.getElementById('gdcv').innerHTML=(gd.vita?'':'l\'FM-1 &egrave; alla 0.44: le voci non riposano, non crescono e non nascono da zero (Riposo e Respiro non fanno niente). Aggiornalo alla <b>0.45</b>. ')+(!mm.fm1?'L\'FM-1 &egrave; prima della 0.46: la Memoria non c\'&egrave; &mdash; a traccia piena il giardino non scrive niente di nuovo e fa tornare i pattern che la traccia ha. Aggiornalo alla <b>0.46</b>':mm.frasi==null?'memoria: tutto il viaggio resta intero; a traccia piena tornano i pattern che la traccia ha':`memoria: la scia dell'FM-1 ricorda ${mm.scia==null?'?':mm.scia>=127?'127 o pi&ugrave;':mm.scia} ${mm.scia==1?'frase':'frasi'}${mm.riciclati?' &middot; in questo set '+mm.riciclati+(mm.riciclati==1?' pattern del giardino ha':' pattern del giardino hanno')+' lasciato il posto a uno nuovo':''}`);}}
let vv='';for(const x of gt){const n=x.t+1;let d='';
if(x.slot!=null)d+=`P${x.slot+1} <small>${h(String(x.how||''))} &middot; ${x.gen?'generazione '+x.gen+' &middot; ':''}frase ${Math.min((x.age||0)+1,x.life||1)} di ${x.life||1}${x.phase&&x.phase!='fiorisce'?' &middot; <b>'+(PHASE[x.phase]||h(String(x.phase)))+'</b>':''}${x.rest_after?' &middot; poi riposa':''}${(x.parents||[]).length?' &middot; da '+x.parents.map(q=>h(String(q))).join(' + '):''}</small>`;
if(x.rests!=null)d+=` <small><b>riposa</b>${x.rests>0?' ancora '+x.rests+(x.rests==1?' frase':' frasi'):''}</small>`;
if(x.next)d+=` <small>&rarr; ${x.back!=null?'torna P'+(x.back+1):'un pattern nuovo'}: ${h(String(x.next))}</small>`;
if(x.wait&&(!x.next||x.wait=='energia'||x.wait=='solo'||x.wait=='sezione'))d+=` <small>${WAIT[x.wait]||h(String(x.wait))}</small>`;
else if(x.slot==null&&x.rests==null&&!x.next)d+='<small>niente ancora</small>';
vv+=`<div class="dev"><b>T${n}</b> <small>${h(String(x.role||''))}${x.habit?' &middot; '+(HABIT[x.habit]||h(String(x.habit))):''}</small> ${d} <button class="sec" onclick="gcmd({cmd:'raccogli',traccia:${n}})">raccogli</button></div>`;}
document.getElementById('gdv').innerHTML=vv;
let hh='';if(ok&&gd.humus){const hu=gd.humus,o=hu.origins||{};hh=`<div class="dev"><b>humus del set</b> <small>${hu.count} semi${hu.kept?', '+hu.kept+' conservati':''}${hu.old?', '+hu.old+' di set passati':''}${Object.keys(o).length?' &middot; '+Object.keys(o).map(k=>h(String(ORIG[k]||k))+' '+o[k]).join(', '):''}</small></div>`;
for(const sd of (hu.newest||[]).slice(0,12)){hh+=`<div class="dev"><small>${h(String(sd.name))} &middot; ${h(String(ORIG[sd.origin]||sd.origin))} &middot; ${sd.hits} colpi su ${sd.length} step${sd.gen?' &middot; generazione '+sd.gen:''}${sd.old?' &middot; di un set passato':''}</small> <button class="sec" data-s="${h(String(sd.id))}" data-on="${sd.kept?0:1}" onclick="gcmd({cmd:'proteggi',seme:this.dataset.s,on:this.dataset.on=='1'})">${sd.kept?'lascia':'conserva'}</button><button class="sec" data-s="${h(String(sd.id))}" onclick="gcmd({cmd:'elimina',seme:this.dataset.s},'Togli questo seme dall\\'humus?')">togli</button></div>`;}}
document.getElementById('gdh').innerHTML=hh;}
PG=s.pagine||'larghe';document.getElementById('pst').innerHTML=PG=='strette'?'<b>strette</b> <small>quattro celle per riga: un telefono in piedi</small>':'<b>larghe</b> <small>dodici celle per riga: il tablet di traverso</small>';
const u=s.update,upd_on=!!(u&&u.running);document.getElementById('ub').disabled=upd_on||s.busy;
document.getElementById('ust').innerHTML=!u?'<small>nessun aggiornamento da quando il Pi &egrave; acceso</small>':u.running?`<b>aggiornamento ${h(u.version)} in corso</b> <small>(la pagina sparisce qualche secondo e torna)</small>`:u.rc===0?`<b>aggiornato a ${h(u.version)}</b>`:u.rc===null?`<b>aggiornamento ${h(u.version)} interrotto</b> <small>(il Pi si &egrave; spento? rifallo)</small>`:`<b>aggiornamento ${h(u.version)} non riuscito</b> <small>(exit ${u.rc}: il log qui sotto)</small>`;
const ul=document.getElementById('ulog');ul.style.display=u?'':'none';ul.textContent=u?u.log.join('\n'):'';
const b=s.banco||{},bon=!!b.running;PIANI=b.piani||{};
{const pi=k=>{const p=PIANI[k];return !p?'':`${k=='fm1'?'L\'FM-1 completo':'Il banco'}: ${p.sessioni} sessioni, ${p.minuti} minuti circa`+(p.scritte?`; le righe del foglio sono ${p.righe}, in ${p.scritte} sessioni (${p.minuti_scritte} minuti da sole)`:'')+'.';};document.getElementById('bri').innerHTML=[pi('banco'),pi('fm1')].filter(x=>x).map(h).join('<br>');}['bm','bp'].forEach(i=>document.getElementById(i).disabled=bon||s.busy||upd_on);
document.getElementById('ub').disabled=upd_on||s.busy;document.getElementById('br').style.display=b.celle?'':'none';
document.getElementById('bst').innerHTML=bon?`<b>${b.modo=='matrice'?'controllo della matrice':b.modo=='rimetti'?'rimetto le celle':b.piano=='fm1'?'FM-1 completo':'prova del banco'} in corso</b> <small>(non toccare l'FM-1)</small>`:b.rc===0?`<b>finito</b> <small>${h(b.quando||'')}</small>`:b.rc!=null?`<b>finito con qualcosa da guardare</b> <small>(exit ${b.rc}: il log qui sotto)</small>`:b.celle?'<b>celle staccate da una prova interrotta</b> <small>(Rimetti le celle)</small>':'<small>mai fatto da quando il Pi &egrave; acceso</small>';
document.getElementById('bsel').style.display=b.ask?'':'none';
const kc=s.celle;document.getElementById('kc').innerHTML=!kc?'<small>il custode non gira</small>':(kc.waiting?'<small>aspetta: la prova del banco tiene l\'FM-1</small><br>':'')+(kc.events.length?kc.events.map(e=>`<div class="row"><span>${h(e[1])}</span><small>${h(e[0])}</small></div>`).join(''):`<small>${kc.cells} celle ricordate, nessuna persa da quando il Pi &egrave; acceso</small>`);
const bl=document.getElementById('blog');bl.style.display=b.log&&b.log.length?'':'none';const atEnd=bl.scrollTop+bl.clientHeight>=bl.scrollHeight-20;bl.textContent=(b.log||[]).join('\n');if(atEnd)bl.scrollTop=bl.scrollHeight;
document.getElementById('bf').innerHTML=(b.files||[]).map(f=>`<div class="row"><a class="mono" href="/banco/${encodeURIComponent(f.name)}">${h(f.name)}</a><small>${(f.size/1024).toFixed(0)} KB${f.where=='sd'?' (sulla SD)':''}</small></div>`).join('');
document.getElementById('dev').innerHTML=s.device?`<b>${h(s.device[0])}</b> <small>[${h(s.device[1])}] ${h(s.device[2])}</small>`:'<small>nessun FM-1 risponde (cavo? un altro programma lo usa?)</small>';
document.getElementById('pk').innerHTML=s.packages.map(p=>`<div class="row"><span class="mono">${h(p.name)} <small>${(p.size/1024).toFixed(0)} KB</small></span><span><button ${s.busy||upd_on?'disabled':''} data-n="${h(p.name)}" onclick="inst(this.dataset.n)">Installa</button> <button class="del" ${s.busy&&s.job==p.name?'disabled':''} data-n="${h(p.name)}" onclick="pkdel(this.dataset.n)">Elimina</button></span></div>`).join('')||'<small>nessun pacchetto: carica un .fwsc</small>';
document.getElementById('log').textContent=(s.job?`[${s.job}] `:'')+s.log.join('\n');
function npost(u){const n=document.getElementById('np').value.trim(),m=document.getElementById('npm');if(!n){m.textContent='scrivi un nome';return null;}m.textContent='...';return fetch(u+'?file='+encodeURIComponent(n),{method:'POST'}).then(async r=>{if(!r.ok){m.textContent=await r.text();return null;}const d=await r.json();location.href='/edit/'+encodeURIComponent(d.name);});}
function newp(){npost('/api/project/new');}
function recv(){npost('/api/fm1/receive');}
document.getElementById('pr').innerHTML=s.projects.map(p=>`<div class="row"><a class="mono" href="/projects/${encodeURIComponent(p.name)}">${h(p.name)}</a><span><a href="/projects/${encodeURIComponent(p.name.replace(/\.sgq$/i,''))}.mid"><small>.mid</small></a> <a href="/edit/${encodeURIComponent(p.name)}"><small><b>editor</b></small></a> <small>${new Date(p.mtime*1000).toLocaleString()}</small></span></div>`).join('')||'<small>nessun progetto esportato</small>';}
async function inst(n){if(!confirm('Installare '+n+' sull\'FM-1? Non spegnere durante la scrittura.'))return;const r=await fetch('/api/install?file='+encodeURIComponent(n),{method:'POST'});if(!r.ok){const d=await r.json().catch(()=>({}));alert(d.error||'non parte');}tick();}
async function pkdel(n){if(!confirm('Cancellare '+n+' dalla libreria del Pi? (Il firmware che l\'FM-1 ha adesso non cambia.)'))return;const r=await fetch('/api/package/delete?file='+encodeURIComponent(n),{method:'POST',headers:{'X-Sagga-Hub':'1'}});if(!r.ok)alert(await r.text());tick();}
async function upd(){const f=document.getElementById('hz').files[0],m=document.getElementById('um');if(!f){m.textContent='scegli lo zip sagga-hub-...';return;}
if(!confirm('Aggiornare il Pi con '+f.name+'? Le sue pagine si riavviano: qualche secondo.'))return;
m.textContent='carico...';const fd=new FormData();fd.append('f',f,f.name);
try{const r=await fetch('/api/update',{method:'POST',body:fd,headers:{'X-Sagga-Hub':'1'}});m.textContent=r.ok?'':await r.text();if(r.ok)document.getElementById('hz').value='';}catch(e){m.textContent='non arriva al Pi: '+e;}tick();}
async function giardino(w){const m=document.getElementById('gdm');
if(!confirm('Giardino '+w+'? Il grid si spegne un paio di secondi e riparte.'))return;
m.textContent='...';try{const r=await fetch('/api/giardino?come='+w,{method:'POST',headers:{'X-Sagga-Hub':'1'}});
m.textContent=r.ok?((await r.json()).riparte?'fatto: il grid riparte':'era gi\u00e0 '+w):await r.text();}catch(e){m.textContent='il Pi non risponde';}tick();}
async function gcmd(c,ask){const m=document.getElementById('gdm');if(ask&&!confirm(ask))return;
try{const r=await fetch('/api/giardino/cmd',{method:'POST',headers:{'X-Sagga-Hub':'1','Content-Type':'application/json'},body:JSON.stringify(c)});
m.textContent=r.ok?'chiesto al giardino':await r.text();}catch(e){m.textContent='il Pi non risponde';}setTimeout(tick,700);}
async function pilota(w){const m=document.getElementById('ilm');
if(!confirm('Pilota '+w+'? Il grid si spegne un paio di secondi e riparte.'))return;
m.textContent='...';try{const r=await fetch('/api/pilota?come='+w,{method:'POST',headers:{'X-Sagga-Hub':'1'}});
m.textContent=r.ok?((await r.json()).riparte?'fatto: il grid riparte':'era gi\u00e0 '+w):await r.text();}catch(e){m.textContent='il Pi non risponde';}tick();}
let PG='larghe';
async function pagine(w){const m=document.getElementById('pm');if(w==PG){m.textContent='sono gi\u00e0 '+w;return;}
if(!confirm('Pagine SAGGA '+w+'? RaspiMIDIHub riparte: per una decina di secondi il MIDI che passa dal Pi si ferma.'))return;
m.textContent='...';try{const r=await fetch('/api/pagine?come='+w,{method:'POST',headers:{'X-Sagga-Hub':'1'}});
m.textContent=r.ok?((await r.json()).riparte?'fatto: RaspiMIDIHub riparte. Fra dieci secondi ricarica le sue pagine':'sono gi\u00e0 '+w):await r.text();}catch(e){m.textContent='il Pi non risponde';}tick();}
async function grid(w){if(w=='scambia'&&!confirm('Scambio il Launchpad sinistro con il destro? Il grid si spegne un paio di secondi e riparte.'))return;
const m=document.getElementById('gm');m.textContent='...';try{const r=await fetch('/api/grid?fai='+w,{method:'POST',headers:{'X-Sagga-Hub':'1'}});m.textContent=r.ok?(w=='scambia'?'scambiati':'riavviato'):await r.text();}catch(e){m.textContent='il Pi non risponde';}tick();}
async function banco(m){const st=document.getElementById('bs').checked,n=document.getElementById('bn').value,k=document.getElementById('bk').value,pl=PIANI[k]||{};
if(m=='prova'&&n=='f'&&!pl.scritte){alert('Questo piano non ha le righe del foglio: aggiorna il Pi.');return;}
const dura=n=='4'?(pl.minuti_4||5):n=='f'?pl.minuti_scritte:(pl.minuti||(k=='fm1'?30:20));
const q=m=='prova'?'Avviare '+(k=='fm1'?'l\'FM-1 completo':'la prova del banco')+(n=='f'?' (solo le righe del foglio: '+pl.righe+')':'')+'? Dura '+dura+' minuti circa: l\'FM-1 si riavvia a ogni sessione, non toccarlo. Il tuo progetto torna in memoria alla fine.'+(st?' I synth tacciono (le loro celle tornano alla fine).':' I synth restano collegati: suoneranno.'):m=='rimetti'?'Rimettere nella matrice le celle staccate?':null;
if(q&&!confirm(q))return;
const r=await fetch('/api/banco?modo='+m+'&stacca='+(st?1:0)+'&sessioni='+(n=='f'?0:n)+'&foglio='+(n=='f'?1:0)+'&piano='+k,{method:'POST',headers:{'X-Sagga-Hub':'1'}});if(!r.ok)alert(await r.text());tick();}
async function pats(){const sel=document.getElementById('pg');const g=sel.value||'TECHNO';const s=await (await fetch('/api/patterns?genre='+g)).json();
if(!sel.options.length){sel.innerHTML=s.genres.map(x=>`<option${x==g?' selected':''}>${x}</option>`).join('');}
document.getElementById('pn').textContent=s.parts.reduce((a,p)=>a+p.list.length,0)+' pattern';
document.getElementById('pl').innerHTML=s.parts.map(p=>`<h2>${h(p.part)} <small>${p.list.length}</small></h2>`+p.list.map((x,i)=>`<div class="row"><span class="mono">${h(x.text)}${x.notes?'<br><small>'+h(x.notes)+'</small>':''}</span><button onclick="del('${g}','${p.part}',${i})">Elimina</button></div>`).join('')).join('');}
async function del(g,p,i){if(!confirm('Eliminare il pattern '+(i+1)+' di '+p+' ('+g+')?'))return;await fetch('/api/patterns/delete?genre='+g+'&part='+p+'&i='+i,{method:'POST'});pats();}
async function progs(){const sel=document.getElementById('qg'),ms=document.getElementById('qm');const g=sel.value||'TECHNO',m=ms.value||'ANY';
const s=await (await fetch('/api/progressions?genre='+g)).json();
if(!sel.options.length){sel.innerHTML=s.genres.map(x=>`<option${x==g?' selected':''}>${x}</option>`).join('');ms.innerHTML=s.moods.map(x=>`<option>${x}</option>`).join('');document.getElementById('am').innerHTML=s.moods.map(x=>`<option>${x}</option>`).join('');}
const l=s.list.map((x,i)=>[x,i]).filter(([x])=>m=='ANY'||x.mood==m);
document.getElementById('qn').textContent=l.length+' progressioni';
document.getElementById('ql').innerHTML=l.map(([x,i])=>`<div class="row"><span class="mono"><small>${h(x.mood)}</small> ${h(x.chords)}${x.name?' <small>'+h(x.name)+'</small>':''}</span><button onclick="pdel('${g}',${i})">Elimina</button></div>`).join('');}
async function pdel(g,i){if(!confirm('Eliminare la progressione '+(i+1)+' di '+g+'?'))return;await fetch('/api/progressions/delete?genre='+g+'&i='+i,{method:'POST'});progs();}
async function padd(){const g=document.getElementById('qg').value||'TECHNO',m=document.getElementById('am').value||'ANY',c=document.getElementById('ac').value;
const r=await fetch('/api/progressions/add?genre='+g+'&mood='+m+'&chords='+encodeURIComponent(c),{method:'POST'});if(!r.ok){alert(await r.text());return;}document.getElementById('ac').value='';progs();}
let ablM={};
async function abl(){const r=await fetch('/api/ableton/canali');if(!r.ok)return;const s=await r.json();ablM=s.macchine||{};
document.getElementById('abl').innerHTML=s.parti.map(p=>`<div class="row"><span class="mono">${p.track}. ${h(p.name)} <small><span data-m="${p.key}">${h(p.machine)}</span> &middot; ${h(p.words.join(' '))}</small></span><label><small>canale</small> <input type="number" min="1" max="16" style="width:4em" data-k="${p.key}" value="${p.canale}" oninput="ablch(this)"></label></div>`).join('');
document.getElementById('abln').value=s.nota_m8==null?'':s.nota_m8;ablnote();}
function ablch(i){const m=document.querySelector(`[data-m="${i.dataset.k}"]`);if(m)m.textContent=ablM[i.value]||('canale '+i.value);}
function ablnote(){const v=document.getElementById('abln').value,n=parseInt(v,10),N=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
document.getElementById('ablnn').textContent=v===''?'vuota: le note del clip':n>=0&&n<=127?'= '+N[n%12]+(Math.floor(n/12)-1)+" sull'FM-1":'da 0 a 127';}
async function ablsave(){const it=[...document.querySelectorAll('#abl input')].map(i=>({key:i.dataset.k,canale:parseInt(i.value,10)}));const v=document.getElementById('abln').value;
const r=await fetch('/api/ableton/canali',{method:'POST',headers:{'Content-Type':'application/json','X-Sagga-Hub':'1'},body:JSON.stringify({canali:it,nota_m8:v===''?null:parseInt(v,10)})});
document.getElementById('ablm').textContent=r.ok?'salvati: valgono dal prossimo progetto':await r.text();}
tick();setInterval(tick,2000);pats();progs();abl();</script></body></html>'''


def multipart_file(content_type, body):
    """the first file field of a multipart/form-data body -> (filename, bytes), or (None, None)"""
    head = ('Content-Type: %s\r\nMIME-Version: 1.0\r\n\r\n' % content_type).encode()
    msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(head + body)
    if not msg.is_multipart():
        return None, None
    for part in msg.iter_parts():
        fn = part.get_filename()
        if fn:
            return fn, part.get_payload(decode=True)
    return None, None


def multipart_form(content_type, body):
    """0.13: the fields of a multipart/form-data body -> ({name: text}, (filename, bytes) of the first file or (None, None))"""
    head = ('Content-Type: %s\r\nMIME-Version: 1.0\r\n\r\n' % content_type).encode()
    msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(head + body)
    fields, f = {}, (None, None)
    if not msg.is_multipart():
        return fields, f
    for part in msg.iter_parts():
        fn = part.get_filename()
        if fn:
            if f[0] is None:
                f = (fn, part.get_payload(decode=True))
        else:
            name = part.get_param('name', header='content-disposition')
            if name:
                fields[name] = (part.get_payload(decode=True) or b'').decode('utf-8', 'replace').strip()
    return fields, f


def multipart_files(content_type, body):
    """0.32.3: the fields and EVERY file of a multipart/form-data body -> ({name: text}, [(filename, bytes)])"""
    head = ('Content-Type: %s\r\nMIME-Version: 1.0\r\n\r\n' % content_type).encode()
    msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(head + body)
    fields, files = {}, []
    if not msg.is_multipart():
        return fields, files
    for part in msg.iter_parts():
        fn = part.get_filename()
        if fn:
            files.append((os.path.basename(fn), part.get_payload(decode=True) or b''))
        else:
            name = part.get_param('name', header='content-disposition')
            if name:
                fields[name] = (part.get_payload(decode=True) or b'').decode('utf-8', 'replace').strip()
    return fields, files


def esc(t):
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def ableton_page(file_name, rep):
    """0.32.3: what DA ABLETON made, as a page: the tracks, the files, what to look at"""
    rows = ''.join('<tr><td>%d</td><td>%s</td><td>%s</td><td>%d</td><td>%s %s</td></tr>%s' % (
        t['track'], esc(t['name']), esc(t['machine']), t['channel'], esc(t['mode']), esc(' '.join(t['patterns'])),
        ''.join('<tr><td></td><td colspan="4"><small>%s</small></td></tr>' % esc(t[k]) for k in ('m8', 'note') if t.get(k)))
        for t in rep['tracks'])
    n = rep.get('nota_m8')                                   # 0.32.6: the M8's note
    nota = (' Nota M8 (N): <b>%d</b> (%s sull\'FM-1).' % (n, esc(sagga_ableton.note_name(n)))) if n is not None else ''
    files = ''.join('<li><span class="mono">%s</span> <small>%s%s</small></li>' % (
        esc(f['file']), esc(f['part'] or '') + (' &middot; pattern ' + esc(', '.join(f['patterns'])) if f['patterns'] else ''),
        ''.join('<br><b>%s</b>' % esc(w) for w in f['warnings'])) for f in rep['files'])
    warns = ''.join('<li><b>%s</b></li>' % esc(w) for w in rep['warnings'])
    bpm = ('%g BPM' % rep['bpm']) if rep['bpm'] else '128 BPM (il tempo non era nei clip)'
    q = urllib.parse.quote(file_name)
    return ('<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>DA ABLETON</title><style>body{font:16px/1.4 system-ui,sans-serif;margin:0;background:#111;color:#eee}'
            'main{padding:12px 16px;max-width:720px;margin:auto}h2{font-size:14px;letter-spacing:.1em;color:#9cf;margin:20px 0 8px}'
            'table{border-collapse:collapse;width:100%%}td{padding:6px 4px;border-bottom:1px solid #333;vertical-align:top}'
            'small{color:#999}b{color:#fc6}a{color:#9cf}.mono{font-family:ui-monospace,monospace;font-size:13px;overflow-wrap:anywhere}'
            'li{margin:6px 0}</style></head><body><main>'
            '<h2>DA ABLETON: %s</h2><p>Nella libreria: <span class="mono">%s</span>, %s, %d scene.%s</p>'
            '<p><a href="/edit/%s"><b>Apri nell\'editor</b></a> (da l&igrave;: Manda all\'FM-1) &middot; <a href="/projects/%s">scarica il .sgq</a>'
            ' &middot; <a href="/">torna al Pi</a></p>'
            '<h2>LE TRACCE</h2><table><tr><td><small>traccia</small></td><td></td><td><small>macchina</small></td>'
            '<td><small>canale</small></td><td><small>pattern</small></td></tr>%s</table>'
            '<h2>I FILE</h2><ul>%s</ul>%s</main></body></html>'
            % (esc(rep['name']), esc(file_name), bpm, rep.get('scenes', 0), nota, q, q, rows, files,
               ('<h2>DA GUARDARE</h2><ul>%s</ul>' % warns) if warns else ''))


def slice_request(fields, name, data):
    """0.13: the BREAK form -> (zip bytes, its file name) or raises sagga_slicer.SliceError with what is wrong"""
    def num(key, kind, lo, hi):
        v = fields.get(key, '').replace(',', '.')
        if not v or v.lower() == 'auto':
            return None
        try:
            x = kind(v)
        except ValueError:
            raise sagga_slicer.SliceError('%s: "%s" non è un numero' % (key, v))
        if not lo <= x <= hi:
            raise sagga_slicer.SliceError('%s: %s fuori da %s..%s' % (key, v, lo, hi))
        return x
    n = num('slices', int, 8, 32) or 16
    pen = num('pen', int, 0, 127)
    zipb, info = sagga_slicer.slice_break(data, name, n, num('bpm', float, 40, 300), num('bars', int, 1, 64), 36 if pen is None else pen)
    return zipb, '%s-%d-slice-%dbpm.zip' % (info['name'], n, int(round(info['bpm'])))


def make_handler(state):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype='text/html; charset=utf-8', extra=None):
            if isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if u.path == '/':
                return self.send(200, PAGE)
            if u.path == '/api/state':
                return self.send(200, json.dumps(state.snapshot()), 'application/json')
            if u.path == '/api/ableton/canali' and sagga_ableton:   # 0.32.3: the parts and their channels (0.32.6: the M8's note)
                cfg = sagga_ableton.load_config(state.proj_dir)
                parts = sagga_ableton.rig(cfg)
                return self.send(200, json.dumps(dict(parti=[dict(key=p.key, name=p.name, track=p.track + 1, machine=p.machine,
                                                                  canale=p.channel + 1, words=list(p.words[:5])) for p in parts],
                                                      nota_m8=sagga_ableton.m8_note(cfg),
                                                      macchine={str(c): sagga_ableton.machine_of(c) for c in range(1, 17)})),
                                 'application/json')
            if u.path == '/api/patterns':                         # 0.11: the patterns of a genre, part by part
                q = urllib.parse.parse_qs(u.query)
                g = q.get('genre', ['TECHNO'])[0].upper()
                if g not in sagga_patterns.GENRES:
                    return self.send(404, 'no such genre', 'text/plain')
                parts = {}
                for _, p, t, n in state.patterns.entries(g):
                    parts.setdefault(p, []).append(dict(text=t, notes=n))
                order = [p for p in sagga_patterns.PARTS if p in parts]
                return self.send(200, json.dumps(dict(genre=g, genres=sagga_patterns.GENRES,
                                                      parts=[dict(part=p, list=parts[p]) for p in order])), 'application/json')
            if u.path == '/api/progressions':                     # 0.11: the progressions of a genre
                q = urllib.parse.parse_qs(u.query)
                g = q.get('genre', ['TECHNO'])[0].upper()
                if g not in sagga_progs.GENRES:
                    return self.send(404, 'no such genre', 'text/plain')
                rows = [dict(mood=m, chords=sagga_progs.name(r), name=n) for _, m, r, n in state.progs.entries(g)]
                return self.send(200, json.dumps(dict(genre=g, genres=sagga_progs.GENRES, moods=sagga_progs.MOODS, list=rows)), 'application/json')
            if u.path.startswith('/edit/') or u.path == '/edit':  # 0.14: the web editor (its project in the address)
                if os.path.isfile(EDITOR):
                    with open(EDITOR, 'rb') as f:
                        return self.send(200, f.read())
                return self.send(404, 'editor non installato', 'text/plain; charset=utf-8')
            if u.path == '/api/pos':                              # 0.15: where the FM-1 is (the editor follows it)
                return self.send(200, json.dumps(state.editor.pos()), 'application/json')
            if u.path.startswith('/banco/'):                     # 0.20.3: a file of the banco's explorer
                p = state.banco_file(urllib.parse.unquote(u.path[len('/banco/'):]))
                if p:
                    with open(p, 'rb') as f:
                        ctype = 'application/json' if p.endswith('.json') else 'text/plain; charset=utf-8'
                        return self.send(200, f.read(), ctype, {'Content-Disposition': 'attachment; filename="%s"' % os.path.basename(p)})
                return self.send(404, 'no such file', 'text/plain')
            if u.path in ('/api/project', '/api/project/versions'):    # 0.14: a project as the editor reads it; its versions
                q = urllib.parse.parse_qs(u.query)
                try:
                    if u.path.endswith('versions'):
                        return self.send(200, json.dumps(dict(versions=state.editor.versions(q.get('file', [''])[0]))), 'application/json')
                    return self.send(200, json.dumps(state.editor.read(q.get('file', [''])[0])), 'application/json')
                except sagga_editor.EditorError as e:
                    return self.send(e.code, str(e), 'text/plain; charset=utf-8')
            if u.path.startswith('/roll/'):
                # 0.23.2: the piano roll of 0.11 is gone (the editor's Tape tab is the piano roll since 0.15). Its Save
                # went through a MIDI file, and what came back was not the project: a TAPE track on another MIDI channel
                # was written onto the track of that number (which became a TAPE, emptied), a transposed one was
                # transposed again, a loop shorter than the longest came back repeated. An old link opens the editor
                name = os.path.basename(urllib.parse.unquote(u.path[len('/roll/'):]))
                return self.send(302, '', 'text/plain', {'Location': '/edit/%s#tape' % urllib.parse.quote(name)})
            if u.path.startswith('/projects/'):
                name = os.path.basename(urllib.parse.unquote(u.path[len('/projects/'):]))
                p = os.path.join(state.proj_dir, name)
                if name.lower().endswith('.sgq') and os.path.isfile(p):
                    with open(p, 'rb') as f:
                        return self.send(200, f.read(), 'application/octet-stream',
                                         {'Content-Disposition': 'attachment; filename="%s"' % name})
                if name.lower().endswith('.mid'):                 # 0.11: the project as a MIDI file, made now
                    src = os.path.join(state.proj_dir, name[:-4] + '.sgq')
                    if os.path.isfile(src):
                        with tempfile.NamedTemporaryFile(suffix='.mid', delete=False) as tf:
                            dst = tf.name
                        ok, msg = sgqmid('sgq2mid', src, dst)
                        try:
                            data = open(dst, 'rb').read() if ok else b''
                        finally:
                            try: os.unlink(dst)
                            except OSError: pass
                        if ok:
                            return self.send(200, data, 'audio/midi', {'Content-Disposition': 'attachment; filename="%s"' % name})
                        return self.send(500, msg, 'text/plain; charset=utf-8')
            return self.send(404, 'not found', 'text/plain')

        def do_POST(self):
            u = urllib.parse.urlparse(self.path)
            # 0.23.2: a POST that comes from a page of another site is refused, whatever it asks (a browser says where
            # the page that sends it lives: Origin). Until now only the update, a package's delete and the banco were
            # kept from other sites (the header below); a page of another site, open on a device of the same network,
            # could upload a file as a firmware and ask for its install. The hub's own pages, curl, the tests: no
            # Origin, or this address
            origin = self.headers.get('Origin')
            if origin is not None and urllib.parse.urlparse(origin).netloc != self.headers.get('Host', ''):
                return self.send(403, 'solo dalla pagina del hub', 'text/plain; charset=utf-8')
            if u.path in ('/api/update', '/api/package/delete', '/api/banco', '/api/ableton/canali', '/api/grid', '/api/pagine', '/api/pilota', '/api/giardino', '/api/giardino/cmd') and self.headers.get(GUARD) != '1':
                return self.send(403, 'solo dalla pagina del hub', 'text/plain; charset=utf-8')
            if u.path == '/api/pagine':                           # 0.34.2: the SAGGA pages wide or tall, RaspiMIDIHub started again
                word = urllib.parse.parse_qs(u.query).get('come', [''])[0]
                err, again = state.pages_set(word)
                if err:
                    return self.send(err[1], err[0], 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True, pagine=word, riparte=again)), 'application/json')
            if u.path == '/api/giardino':                         # 0.43: the garden on or off, the bridge started again
                word = urllib.parse.parse_qs(u.query).get('come', [''])[0]
                err, again = state.garden_set(word)
                if err:
                    return self.send(err[1], err[0], 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True, giardino=word, riparte=again)), 'application/json')
            if u.path == '/api/giardino/cmd':                     # 0.43: harvest, keep, throw away, a new garden
                try:
                    n = int(self.headers.get('Content-Length') or 0)
                    cmd = json.loads(self.rfile.read(min(n, 4096)) or b'{}')
                except (ValueError, OSError):
                    cmd = None
                err = state.garden_cmd(cmd)
                if err:
                    return self.send(err[1], err[0], 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True)), 'application/json')
            if u.path == '/api/pilota':                           # 0.42: the pilot in the grid's bridge on or off, the bridge started again
                word = urllib.parse.parse_qs(u.query).get('come', [''])[0]
                err, again = state.pilot_set(word)
                if err:
                    return self.send(err[1], err[0], 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True, pilota=word, riparte=again)), 'application/json')
            if u.path == '/api/grid':                             # 0.33: the grid's sides exchanged, its bridge started again
                what = urllib.parse.parse_qs(u.query).get('fai', [''])[0]
                err = state.grid_swap() if what == 'scambia' else state.grid_restart() if what == 'riavvia' else ('non so cosa fare', 400)
                if err:
                    return self.send(err[1], err[0], 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True)), 'application/json')
            if u.path == '/api/banco':                            # 0.20.3: the banco's explorer starts
                q = urllib.parse.parse_qs(u.query)
                try:
                    n = max(0, min(200, int(q.get('sessioni', ['0'])[0] or 0)))
                except ValueError:
                    n = 0
                err = state.start_banco(q.get('modo', [''])[0], stacca=q.get('stacca', ['1'])[0] != '0', sessioni=n,
                                        piano=q.get('piano', ['banco'])[0], foglio=q.get('foglio', ['0'])[0] == '1')
                if err:
                    return self.send(err[1], err[0], 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True)), 'application/json')
            if u.path.startswith('/api/fm1/') and state.banco_running():   # (it holds the FM-1)
                return self.send(409, "l'esploratore del banco sta usando l'FM-1: aspetta che finisca", 'text/plain; charset=utf-8')
            if u.path == '/api/package/delete':                   # 0.20.1: a package of the library away
                q = urllib.parse.parse_qs(u.query)
                err = state.delete_package(q.get('file', [''])[0])
                if err:
                    return self.send(err[1], err[0], 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True)), 'application/json')
            if u.path == '/api/update':                           # 0.20.1: the Pi updates itself from a sagga-hub zip
                n = int(self.headers.get('Content-Length', '0') or 0)
                if n <= 0 or n > 32 * 1024 * 1024:
                    return self.send(400, 'upload vuoto o troppo grande', 'text/plain; charset=utf-8')
                name, data = multipart_file(self.headers.get('Content-Type', ''), self.rfile.read(n))
                if not name or not data:
                    return self.send(400, 'serve lo zip sagga-hub-X.zip', 'text/plain; charset=utf-8')
                try:
                    ver = state.start_update(name, data)
                except UpdateError as e:
                    return self.send(e.code, str(e), 'text/plain; charset=utf-8')
                except OSError as e:
                    return self.send(500, 'non riesco: %s' % e, 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True, version=ver)), 'application/json')
            if u.path == '/api/install':
                q = urllib.parse.parse_qs(u.query)
                err = state.install(q.get('file', [''])[0])
                return self.send(400 if err else 200, json.dumps(dict(error=err)), 'application/json')
            if u.path == '/api/patterns/delete':                  # 0.11: a pattern of the Pi's away
                q = urllib.parse.parse_qs(u.query)
                g, p = q.get('genre', [''])[0].upper(), q.get('part', [''])[0].upper()
                try:
                    k = int(q.get('i', ['-1'])[0])
                    ok = state.patterns.delete(g, p, k)
                except (ValueError, OSError) as e:
                    return self.send(500, 'non riesco: %s' % e, 'text/plain; charset=utf-8')
                return self.send(200 if ok else 404, json.dumps(dict(ok=ok)), 'application/json')
            if u.path == '/api/progressions/delete':              # 0.11: a progression of the Pi's away
                q = urllib.parse.parse_qs(u.query)
                g = q.get('genre', [''])[0].upper()
                try:
                    ok = state.progs.delete(g, int(q.get('i', ['-1'])[0]))
                except (ValueError, OSError) as e:
                    return self.send(500, 'non riesco: %s' % e, 'text/plain; charset=utf-8')
                return self.send(200 if ok else 404, json.dumps(dict(ok=ok)), 'application/json')
            if u.path == '/api/progressions/add':                 # 0.11: a progression written on the page
                q = urllib.parse.parse_qs(u.query)
                g, m = q.get('genre', [''])[0].upper(), q.get('mood', ['ANY'])[0].upper()
                try:
                    k = state.progs.add(g, m, sagga_progs.parse(q.get('chords', [''])[0]))
                except ValueError as e:
                    return self.send(400, 'non è una progressione: %s' % e, 'text/plain; charset=utf-8')
                except OSError as e:
                    return self.send(500, 'non riesco: %s' % e, 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True, i=k)), 'application/json')
            if u.path == '/api/roll':                              # (0.23.2: gone with the page - see /roll/ above)
                return self.send(410, 'il piano roll è nell\'editor, scheda Tape: ricarica la pagina del Pi', 'text/plain; charset=utf-8')
            if u.path.startswith('/api/project') or u.path.startswith('/api/fm1/'):   # 0.14: the editor writes, the FM-1 in / out
                q = urllib.parse.parse_qs(u.query)
                name = q.get('file', [''])[0]
                n = int(self.headers.get('Content-Length', '0') or 0)
                if n > 16 * 1024 * 1024:
                    return self.send(400, 'troppo grande', 'text/plain; charset=utf-8')
                body = self.rfile.read(n) if n > 0 else b''
                ed = state.editor
                try:
                    if u.path == '/api/project':
                        try:
                            req = json.loads(body.decode('utf-8') or '{}')
                        except ValueError:
                            return self.send(400, 'JSON non valido', 'text/plain; charset=utf-8')
                        out = ed.save(name, req.get('changes', []), req.get('rev'))
                    elif u.path == '/api/project/new':
                        out = ed.new(name)
                    elif u.path == '/api/project/restore':
                        out = ed.restore(name, q.get('v', [''])[0])
                    elif u.path == '/api/fm1/receive':
                        out = ed.receive(name)
                    elif u.path == '/api/fm1/send':
                        out = dict(msg=ed.send(name))
                    elif u.path == '/api/fm1/preview':           # 0.15: the FM-1 plays what the page touched
                        try:
                            req = json.loads(body.decode('utf-8') or '{}')
                        except ValueError:
                            return self.send(400, 'JSON non valido', 'text/plain; charset=utf-8')
                        out = ed.preview(req.get('t'), req.get('notes') or [], req.get('vel', 100), req.get('gate', 250), req.get('tape'))
                    elif u.path == '/api/fm1/patterns':          # 0.36: a pattern of some tracks into the project the FM-1 plays
                        try:
                            req = json.loads(body.decode('utf-8') or '{}')
                        except ValueError:
                            return self.send(400, 'JSON non valido', 'text/plain; charset=utf-8')
                        out = ed.send_patterns(name, req.get('pat'), req.get('tracks') or [], bool(req.get('go')))
                    else:
                        return self.send(404, 'not found', 'text/plain')
                except sagga_editor.EditorError as e:
                    return self.send(e.code, str(e), 'text/plain; charset=utf-8')
                except OSError as e:
                    return self.send(500, 'non riesco a scrivere: %s' % e, 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(out), 'application/json')
            if u.path == '/api/slice':                             # 0.13: a break into slices, back as a zip
                n = int(self.headers.get('Content-Length', '0') or 0)
                if n <= 0 or n > 24 * 1024 * 1024:
                    return self.send(400, 'upload vuoto o troppo grande (un break: qualche battuta di WAV)', 'text/plain; charset=utf-8')
                fields, (name, data) = multipart_form(self.headers.get('Content-Type', ''), self.rfile.read(n))
                if not name or not data:
                    return self.send(400, 'serve un file .wav', 'text/plain; charset=utf-8')
                try:
                    zipb, zname = slice_request(fields, name, data)
                except sagga_slicer.SliceError as e:
                    return self.send(400, 'non riesco a tagliarlo: %s' % e, 'text/plain; charset=utf-8')
                return self.send(200, zipb, 'application/zip', {'Content-Disposition': 'attachment; filename="%s"' % zname})
            if u.path.startswith('/api/ableton') and not sagga_ableton:
                return self.send(500, 'sagga_ableton.py non installato: rilancia install_hub.sh', 'text/plain; charset=utf-8')
            if u.path == '/api/ableton/canali':                    # 0.32.3: the channels of the parts, kept in the library
                n = int(self.headers.get('Content-Length', '0') or 0)
                try:
                    cfg = sagga_ableton.config_from_page(json.loads(self.rfile.read(min(n, 65536)).decode('utf-8') or 'null'),
                                                         sagga_ableton.load_config(state.proj_dir))
                except (ValueError, sagga_ableton.AbletonError) as e:
                    return self.send(400, 'non salvati: %s' % e, 'text/plain; charset=utf-8')
                try:
                    state.writer.write(os.path.join(state.proj_dir, sagga_ableton.CONFIG), json.dumps(cfg, indent=1).encode())
                except Exception as e:
                    return self.send(500, 'non riesco a scrivere: %s' % e, 'text/plain; charset=utf-8')
                return self.send(200, json.dumps(dict(ok=True)), 'application/json')
            if u.path == '/api/ableton':                           # 0.32.3: Ableton's clips -> a project of steps
                n = int(self.headers.get('Content-Length', '0') or 0)
                if n <= 0 or n > 16 * 1024 * 1024:
                    return self.send(400, 'upload vuoto o troppo grande', 'text/plain; charset=utf-8')
                fields, files = multipart_files(self.headers.get('Content-Type', ''), self.rfile.read(n))
                files = [f for f in files if f[0].lower().endswith(('.mid', '.midi'))]
                if not files:
                    return self.send(400, 'servono i file .mid dei clip', 'text/plain; charset=utf-8')
                try:
                    name = sagga_editor.clean_name(fields.get('nome', ''))
                except sagga_editor.EditorError as e:
                    return self.send(400, str(e), 'text/plain; charset=utf-8')
                bpm = None
                if fields.get('bpm'):
                    try:
                        bpm = float(fields['bpm'].replace(',', '.'))
                    except ValueError:
                        bpm = 0
                    if not 20 <= bpm <= 300:
                        return self.send(400, 'BPM: un numero da 20 a 300 (vuoto: dai clip)', 'text/plain; charset=utf-8')
                try:
                    data, rep = sagga_ableton.build(files, name[:-4], sagga_ableton.load_config(state.proj_dir), bpm)
                except sagga_ableton.AbletonError as e:
                    return self.send(400, 'non riesco a fare il progetto: %s' % e, 'text/plain; charset=utf-8')
                p = os.path.join(state.proj_dir, name)
                try:
                    if os.path.exists(p):                         # (the one that was there stays among its versions)
                        state.editor._keep_version(p)
                    state.writer.write(p, data)
                except Exception as e:
                    return self.send(500, 'non riesco a scrivere: %s' % e, 'text/plain; charset=utf-8')
                return self.send(200, ableton_page(name, rep))
            if u.path == '/api/upload':
                n = int(self.headers.get('Content-Length', '0') or 0)
                if n <= 0 or n > 4 * 1024 * 1024:
                    return self.send(400, 'upload vuoto o troppo grande', 'text/plain; charset=utf-8')
                name, data = multipart_file(self.headers.get('Content-Type', ''), self.rfile.read(n))
                low = (name or '').lower()
                if not name or not (low.endswith('.fwsc') or low.endswith('.sgq') or low.endswith('.mid') or low.endswith('.midi')):
                    return self.send(400, 'serve un file .fwsc, .sgq o .mid', 'text/plain; charset=utf-8')
                try:
                    if low.endswith('.fwsc'):
                        state.writer.write(os.path.join(state.fw_dir, os.path.basename(name)), data)
                    elif low.endswith('.sgq'):
                        state.writer.write(os.path.join(state.proj_dir, os.path.basename(name)), data)
                    else:                                           # 0.11: a MIDI file -> a project of TAPE tracks
                        with tempfile.NamedTemporaryFile(suffix='.mid', delete=False) as tf:
                            tf.write(data); src = tf.name
                        dst = src[:-4] + '.sgq'
                        ok, msg = sgqmid('mid2sgq', src, dst)
                        try:
                            if ok:
                                out = os.path.splitext(os.path.basename(name))[0] + '.sgq'
                                state.writer.write(os.path.join(state.proj_dir, out), open(dst, 'rb').read())
                        finally:
                            for p in (src, dst):
                                try: os.unlink(p)
                                except OSError: pass
                        if not ok:
                            return self.send(400, 'il file MIDI non si converte: %s' % msg, 'text/plain; charset=utf-8')
                except Exception as e:
                    return self.send(500, 'non riesco a scrivere: %s' % e, 'text/plain; charset=utf-8')
                self.send_response(303)
                self.send_header('Location', '/')
                self.end_headers()
                return None
            return self.send(404, 'not found', 'text/plain')
    return H


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--dir', default='/boot/firmware/sagga/firmware')
    ap.add_argument('--projects', default='/boot/firmware/sagga')
    ap.add_argument('--port', type=int, default=8090)
    ap.add_argument('--bind', default='0.0.0.0')
    ap.add_argument('--hub', default='http://127.0.0.1', help="RaspiMIDIHub's API (the keeper of the FM-1's cells)")
    ap.add_argument('--senza-custode', action='store_true', help="the FM-1's cells are not kept")
    a = ap.parse_args(argv)
    state = State(a.dir, a.projects)
    if not a.senza_custode and sagga_celle is not None:    # 0.20.9: the FM-1's cells RaspiMIDIHub loses, put back
        state.keeper = sagga_celle.Keeper(sagga_celle.HubAPI(a.hub), path=os.path.join(a.projects, 'celle-fm1.json'),
                                          write=state.writer.write, say=lambda t: print('celle:', t, file=sys.stderr, flush=True))
        threading.Thread(target=sagga_celle.run_forever, args=(state.keeper, state.banco_running), daemon=True).start()
    if state.fm1_key() is not None:                        # 0.23.2 (a Pi: /proc has ALSA; elsewhere the page asks, every 5 s)
        state.watched = True
        threading.Thread(target=watch_fm1, args=(state,), daemon=True).start()
    try:
        with state.writer.writable():
            pass                                            # (the folder exists from now on)
    except Exception as e:
        print('firmware folder %s: %s' % (a.dir, e), file=sys.stderr, flush=True)
    srv = ThreadingHTTPServer((a.bind, a.port), make_handler(state))
    print('SAGGA HUB firmware library on http://%s:%d  (%s)' % (a.bind, a.port, a.dir), file=sys.stderr, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
