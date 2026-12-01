"""Crash/hang diagnostics + single-instance guard + safe exit. Shared by ARCWorks apps.
Everything is best-effort: a failure here must never stop the app from starting."""
import os, sys, time, logging, threading, faulthandler, traceback
from logging.handlers import RotatingFileHandler

IS_WIN = sys.platform == 'win32'
log = logging.getLogger('arcworks')
_fh_file = None


def data_dir(app_folder):
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    return os.path.join(base, 'ARCWorksPH', app_folder)


def setup(app_folder, version):
    """Rotating log + faulthandler + excepthooks. Returns the logs folder."""
    global _fh_file
    d = os.path.join(data_dir(app_folder), 'logs')
    try:
        os.makedirs(d, exist_ok=True)
        h = RotatingFileHandler(os.path.join(d, 'app.log'), maxBytes=512 * 1024, backupCount=3, encoding='utf-8')
        h.setFormatter(logging.Formatter('%(asctime)s %(levelname)s [%(threadName)s] %(name)s: %(message)s'))
        root = logging.getLogger(); root.addHandler(h); root.setLevel(logging.INFO)
        logging.getLogger('pywebview').setLevel(logging.WARNING)
        _fh_file = open(os.path.join(d, 'faulthandler.log'), 'a', encoding='utf-8')
        _fh_file.write('\n=== start %s v%s pid %d ===\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), version, os.getpid()))
        _fh_file.flush()
        faulthandler.enable(file=_fh_file, all_threads=True)
    except Exception:
        pass

    def hook(t, v, tb):
        log.error('Uncaught exception:\n%s', ''.join(traceback.format_exception(t, v, tb)))
    sys.excepthook = hook
    threading.excepthook = lambda a: log.error('Thread %s crashed:\n%s', getattr(a.thread, 'name', '?'),
                                               ''.join(traceback.format_exception(a.exc_type, a.exc_value, a.exc_traceback)))
    log.info('Starting v%s (python %s, frozen=%s)', version, sys.version.split()[0], getattr(sys, 'frozen', False))
    return d


def dump_stacks(reason):
    try:
        if _fh_file:
            _fh_file.write('\n--- %s %s ---\n' % (time.strftime('%H:%M:%S'), reason)); _fh_file.flush()
            faulthandler.dump_traceback(file=_fh_file, all_threads=True); _fh_file.flush()
    except Exception:
        pass


def js_error(msg):
    log.warning('JS: %s', str(msg)[:2000])


# ---------- single instance ----------
_mutex = None


def single_instance(name, on_second):
    """True if we are the first copy. A second copy signals the first (which calls on_second) and returns False."""
    global _mutex
    if not IS_WIN:
        return True
    try:
        import ctypes
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.CreateMutexW.restype = k.CreateEventW.restype = ctypes.c_void_p
        k.OpenEventW.restype = ctypes.c_void_p
        _mutex = k.CreateMutexW(None, False, 'Local\\%s.Mutex' % name)
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            ev = k.OpenEventW(0x0002, False, 'Local\\%s.Show' % name)  # EVENT_MODIFY_STATE
            try:
                ctypes.windll.user32.AllowSetForegroundWindow(-1)
            except Exception:
                pass
            if ev:
                k.SetEvent(ctypes.c_void_p(ev)); k.CloseHandle(ctypes.c_void_p(ev))
            return False
        ev = k.CreateEventW(None, False, False, 'Local\\%s.Show' % name)

        def wait():
            while True:
                if k.WaitForSingleObject(ctypes.c_void_p(ev), 0xFFFFFFFF) == 0:
                    try:
                        on_second()
                    except Exception:
                        log.exception('bring-to-front failed')
        threading.Thread(target=wait, name='single-instance', daemon=True).start()
    except Exception:
        log.exception('single_instance check failed')
    return True


# ---------- GUI hang watchdog ----------
def watchdog(get_hwnd, every=5.0, timeout_ms=4000):
    """Pings the window with WM_NULL. If the GUI thread doesn't answer in time, log + dump all thread stacks."""
    if not IS_WIN:
        return
    import ctypes
    from ctypes import wintypes as W
    u = ctypes.WinDLL('user32')
    u.SendMessageTimeoutW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM, W.UINT, W.UINT, ctypes.POINTER(ctypes.c_size_t)]

    def run():
        hung_since = None
        while True:
            time.sleep(every)
            try:
                h = get_hwnd()
                if not h:
                    continue
                r = ctypes.c_size_t()
                t0 = time.time()
                ok = u.SendMessageTimeoutW(h, 0, 0, 0, 0x0002, timeout_ms, ctypes.byref(r))  # SMTO_ABORTIFHUNG
                if not ok:
                    if hung_since is None:
                        hung_since = t0
                        log.error('GUI thread not responding (>%d ms) - dumping stacks', timeout_ms)
                        dump_stacks('GUI hang detected')
                elif hung_since is not None:
                    log.warning('GUI recovered after %.1f s', time.time() - hung_since); hung_since = None
            except Exception:
                pass
    threading.Thread(target=run, name='watchdog', daemon=True).start()


def hard_exit(code=0):
    """Leave without waiting for stuck worker threads (pywebview bridge threads are non-daemon and
    can block forever in evaluate_js after the window is gone -> 'stopped interacting' on close)."""
    try:
        log.info('Exit'); logging.shutdown()
    except Exception:
        pass
    os._exit(code)
