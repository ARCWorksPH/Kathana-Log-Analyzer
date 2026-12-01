"""ARCWorks Kathana Log Analyzer - Auto Export.
Pure logic (testable anywhere) + a small Windows engine: every N minutes it focuses the game,
clicks the Export button (log window kept open by the user) with SendInput, then copies the new
export into a session folder. No other game interaction."""
import os, re, sys, time, shutil, threading
from datetime import datetime

TS = re.compile(r'\((\d{8}),(\d{2}):(\d{2}):(\d{2})\)')
DEFAULT_FOLDER = r'C:\Program Files (x86)\Steam\steamapps\common\Kathana\userdata\chatlog'
HINT_LOG = 'No new file - is the log window still open and in the same spot? Re-set the Export button if you moved it.'

# ---------- pure logic ----------
def to_rel(x, y, client):
    """Screen point -> fraction of the game client area (client = (left, top, width, height))."""
    l, t, w, h = client
    return (round((x - l) / w, 5), round((y - t) / h, 5)) if w and h else (0.0, 0.0)

def to_abs(rel, client):
    l, t, w, h = client
    return (int(round(l + rel[0] * w)), int(round(t + rel[1] * h)))

def ts_range(text):
    """(oldest, newest) datetime of timestamped lines, or (None, None)."""
    ts = []
    for m in TS.finditer(text):
        d, hh, mm, ss = m.groups()
        try: ts.append(datetime(int(d[:4]), int(d[4:6]), int(d[6:]), int(hh), int(mm), int(ss)))
        except ValueError: pass
    return (min(ts), max(ts)) if ts else (None, None)

def list_txt(folder):
    try: return {os.path.join(folder, f): os.path.getmtime(os.path.join(folder, f))
                 for f in os.listdir(folder) if f.lower().endswith('.txt')}
    except OSError: return {}

def find_new_file(before, after, since):
    """Newest file that is new or re-written (mtime changed) after `since` (epoch). None if nothing."""
    cand = [(m, p) for p, m in after.items() if m >= since - 1 and before.get(p) != m]
    return max(cand)[1] if cand else None

def fresh(newest, now, max_age_s=120):
    return newest is not None and abs((now - newest).total_seconds()) <= max_age_s

def coverage(ranges):
    """ranges: list of (oldest, newest) in export order. Returns dict with gaps (start, end, seconds)."""
    rs = sorted([r for r in ranges if r[0]], key=lambda r: r[1])
    gaps, covered_to = [], None
    for o, n in rs:
        if covered_to is not None and o > covered_to:
            gaps.append((covered_to, o, (o - covered_to).total_seconds()))
        covered_to = n if covered_to is None else max(covered_to, n)
    return {'start': rs[0][0] if rs else None, 'end': covered_to, 'gaps': gaps, 'files': len(rs)}

# ---------- Windows engine ----------
WIN = sys.platform == 'win32'
if WIN:
    import ctypes
    from ctypes import wintypes as W
    U = ctypes.windll.user32
    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [('dx', W.LONG), ('dy', W.LONG), ('mouseData', W.DWORD), ('dwFlags', W.DWORD),
                    ('time', W.DWORD), ('dwExtraInfo', ctypes.c_size_t)]
    class INPUT(ctypes.Structure):
        class _U(ctypes.Union): _fields_ = [('mi', MOUSEINPUT), ('pad', ctypes.c_byte * 32)]
        _anonymous_ = ('u',); _fields_ = [('type', W.DWORD), ('u', _U)]

def list_windows():
    if not WIN: return []
    out = []
    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(h, _):
        if U.IsWindowVisible(h):
            n = U.GetWindowTextLengthW(h)
            if n:
                b = ctypes.create_unicode_buffer(n + 1); U.GetWindowTextW(h, b, n + 1)
                out.append({'hwnd': int(h), 'title': b.value})
        return True
    U.EnumWindows(cb, 0)
    return out

def find_window(match):
    m = (match or 'Kathana').lower()
    for w in list_windows():
        if m in w['title'].lower() and 'log analyzer' not in w['title'].lower(): return w
    return None

def client_rect(hwnd):
    r = W.RECT(); U.GetClientRect(hwnd, ctypes.byref(r))
    p = W.POINT(0, 0); U.ClientToScreen(hwnd, ctypes.byref(p))
    return (p.x, p.y, r.right - r.left, r.bottom - r.top)

def cursor_pos():
    p = W.POINT(); U.GetCursorPos(ctypes.byref(p)); return (p.x, p.y)

def focus(hwnd):
    if U.IsIconic(hwnd): U.ShowWindow(hwnd, 9)
    U.keybd_event(0x12, 0, 0, 0); U.keybd_event(0x12, 0, 2, 0)  # ALT tap lets SetForegroundWindow work
    U.SetForegroundWindow(hwnd); time.sleep(0.25)
    return U.GetForegroundWindow() == hwnd

def click(x, y):
    vw, vh = U.GetSystemMetrics(78), U.GetSystemMetrics(79); vx, vy = U.GetSystemMetrics(76), U.GetSystemMetrics(77)
    ax, ay = int((x - vx) * 65535 / max(vw - 1, 1)), int((y - vy) * 65535 / max(vh - 1, 1))
    def send(flags):
        i = INPUT(type=0); i.mi = MOUSEINPUT(ax, ay, 0, flags | 0x8000 | 0x4000, 0, 0)  # ABSOLUTE|VIRTUALDESK
        U.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
    send(0x0001); time.sleep(0.08); send(0x0002); time.sleep(0.06); send(0x0004)  # move, down, up

class Engine:
    """One export cycle + the timed loop. `cfg` is the settings dict section 'autoexport'."""
    def __init__(self, cfg, data_dir):
        self.cfg, self.data_dir = cfg, data_dir
        self.running, self.thread, self.lock = False, None, threading.Lock()
        self.reset()
    def reset(self):
        self.session, self.files, self.ranges, self.done, self.fails = None, [], [], 0, 0
        self.next_at, self.msg, self.hint, self.ends_at = None, 'Idle', '', None
    def status(self):
        cov = coverage(self.ranges)
        f = lambda d: d.strftime('%H:%M:%S') if d else '-'
        return {'running': self.running, 'done': self.done, 'fails': self.fails, 'msg': self.msg, 'hint': self.hint,
                'session': self.session, 'files': [os.path.basename(p) for p in self.files],
                'next_in': max(0, int(self.next_at - time.time())) if self.running and self.next_at else None,
                'cov_start': f(cov['start']), 'cov_end': f(cov['end']),
                'gaps': [{'from': f(a), 'to': f(b), 's': int(s)} for a, b, s in cov['gaps']]}
    def _game(self):
        w = find_window(self.cfg.get('match', 'Kathana'))
        if not w: raise RuntimeError('Game window not found (title contains "%s")' % self.cfg.get('match', 'Kathana'))
        return w['hwnd']
    def export_once(self):
        c = self.cfg
        if not c.get('export_pos'): raise RuntimeError('Set the Export button first')
        folder = c.get('folder') or DEFAULT_FOLDER
        hwnd = self._game(); prev = U.GetForegroundWindow()
        before, t0 = list_txt(folder), time.time()
        try:
            if not focus(hwnd): self.msg = 'Could not bring the game to the front'
            cr = client_rect(hwnd)
            click(*to_abs(c['export_pos'], cr))
        finally:
            time.sleep(0.3)
            if prev and prev != hwnd:
                try: focus(prev)
                except Exception: pass
        new = None
        for _ in range(10):  # up to ~5 s for the file to appear
            time.sleep(0.5); new = find_new_file(before, list_txt(folder), t0)
            if new: break
        if not new: return None
        text = open(new, 'rb').read().decode('utf-8', 'replace')
        o, n = ts_range(text)
        if not fresh(n, datetime.now()): return None
        return new, (o, n)
    def _store(self, path, rng):
        if not self.session:
            self.session = os.path.join(self.data_dir, 'sessions', datetime.now().strftime('%Y-%m-%d_%H%M%S'))
            os.makedirs(self.session, exist_ok=True)
        dst = os.path.join(self.session, 'export_%02d.txt' % (len(self.files) + 1))
        shutil.copy2(path, dst); self.files.append(dst); self.ranges.append(rng); self.done += 1
    def cycle(self):
        with self.lock:
            r = None
            for attempt in range(2):
                try: r = self.export_once()
                except Exception as e: self.msg = 'Error: %s' % e; return False
                if r: break
            if not r:
                self.fails += 1; self.msg = 'No new export file appeared'
                self.hint = HINT_LOG
                return False
            self._store(*r); self.hint = ''
            g = coverage(self.ranges)['gaps']
            self.msg = ('Export %d saved' % self.done) + (' - GAP found, shorten the interval!' if g else '')
            return True
    def start(self):
        if self.running: return
        self.reset(); self.running = True
        c = self.cfg; mins = max(3, float(c.get('interval_min', 10)))
        total = c.get('total_min') or 0; count = int(c.get('count') or 0)
        self.ends_at = time.time() + total * 60 if total else None
        def loop():
            n = 0
            while self.running:
                self.cycle(); n += 1
                if (count and n >= count) or (self.ends_at and time.time() + mins * 60 > self.ends_at + 30): break
                self.next_at = time.time() + mins * 60
                while self.running and time.time() < self.next_at: time.sleep(0.5)
            if self.running: self.msg = 'Finished - %d exports. %s' % (self.done, self.msg)
            self.running = False; self.next_at = None
        self.thread = threading.Thread(target=loop, daemon=True); self.thread.start()
    def stop(self):
        self.running = False; self.msg = 'Stopped - %d exports' % self.done

class Hotkey:
    """Global Ctrl+E (RegisterHotKey) on its own thread; ok=False if the combo is taken."""
    def __init__(self, cb):
        self.cb, self.ok, self.tid = cb, None, None
        if WIN: threading.Thread(target=self._run, daemon=True).start()
    def _run(self):
        self.tid = ctypes.windll.kernel32.GetCurrentThreadId()
        self.ok = bool(U.RegisterHotKey(None, 0xAE1, 0x0002 | 0x4000, 0x45))  # CTRL|NOREPEAT + E
        if not self.ok: return
        msg = W.MSG()
        while U.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0312:
                # run off the message-loop thread so the hotkey loop never stalls
                threading.Thread(target=self._safe_cb, daemon=True).start()
        U.UnregisterHotKey(None, 0xAE1)
    def _safe_cb(self):
        try: self.cb()
        except Exception: pass
    def stop(self):
        if WIN and self.tid: U.PostThreadMessageW(self.tid, 0x0012, 0, 0)  # WM_QUIT
