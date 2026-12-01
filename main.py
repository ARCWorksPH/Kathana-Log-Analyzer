"""ARCWorks Kathana Log Analyzer 1.1.1 - desktop shell (pywebview + HTML UI).
1.1.1: crash/hang log, single instance, atomic settings save, safe exit, one-dir build."""
import os, sys, json, threading, logging
import diag
import webview
import kla_parser as P
import autoexport as AE

APP = 'ARCWorks Kathana Log Analyzer'
VERSION = '1.1.1'
BASE = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), 'ARCWorksPH', 'KathanaLogAnalyzer')
os.makedirs(DATA, exist_ok=True)
SETTINGS = os.path.join(DATA, 'settings.json')

log = logging.getLogger('analyzer')
_save_lock = threading.Lock()

def load_settings():
    try:
        with open(SETTINGS, encoding='utf-8') as f:
            s = json.load(f)
        if isinstance(s, dict): return s
    except Exception: pass
    return {'recent': [], 'seen_disclaimer': False}

def save_settings(s):
    """Atomic write (tmp + replace) so a crash mid-save can't leave a broken settings file."""
    try:
        with _save_lock:
            tmp = SETTINGS + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(s, f, indent=1)
            os.replace(tmp, SETTINGS)
    except Exception: log.exception('save settings failed')

class Api:
    def __init__(self):
        self.s = load_settings(); self.win = None
        self.ae_cfg = self.s.setdefault('autoexport', {'match': 'Kathana', 'folder': AE.DEFAULT_FOLDER, 'interval_min': 10,
                                                     'total_min': 60, 'count': 0, 'hotkey': True})
        self.ae = AE.Engine(self.ae_cfg, os.path.join(os.environ.get('LOCALAPPDATA', DATA), 'ARCWorksPH', 'KathanaLogAnalyzer'))
        self.hk = AE.Hotkey(self.ae_toggle) if self.ae_cfg.get('hotkey', True) else None
    # ---- Auto Export ----
    def ae_get(self):
        return {'cfg': self.ae_cfg, 'status': self.ae.status(), 'win': AE.WIN,
                'hotkey_ok': None if not self.hk else self.hk.ok}
    def ae_set(self, cfg):
        [self.ae_cfg.pop(k, None) for k in ('log_pos', 'reopen', 'wait_ms')]; self.ae_cfg.update(cfg); save_settings(self.s); return self.ae_get()
    def js_error(self, msg): diag.js_error(msg)
    def ae_windows(self): return AE.list_windows()
    def ae_capture(self, which, secs=3):
        """Countdown is shown in the UI; here we wait then read the cursor relative to the game client area."""
        import time; time.sleep(secs)
        if not AE.WIN: return {'error': 'Windows only'}
        w = AE.find_window(self.ae_cfg.get('match'))
        if not w: return {'error': 'Game window not found'}
        cr = AE.client_rect(w['hwnd']); x, y = AE.cursor_pos(); rel = AE.to_rel(x, y, cr)
        if not (0 <= rel[0] <= 1 and 0 <= rel[1] <= 1): return {'error': 'Cursor was outside the game window'}
        self.ae_cfg[which + '_pos'] = rel
        save_settings(self.s); return {'pos': rel}
    def ae_test(self):
        if not AE.WIN: return {'error': 'Windows only'}
        try: r = self.ae.export_once()
        except Exception as e: return {'error': str(e)}
        return {'ok': bool(r), 'file': r and os.path.basename(r[0]), 'hint': '' if r else AE.HINT_LOG}
    def ae_start(self):
        if not AE.WIN: return self.ae_get()
        self.ae.start(); return self.ae_get()
    def ae_stop(self): self.ae.stop(); return self.ae_get()
    def ae_toggle(self):
        if self.ae.running: self.ae.stop()
        elif AE.WIN: self.ae.start()
    def ae_analyze(self, folder=None):
        folder = folder or self.ae.session
        if not folder: return {'error': 'No session yet'}
        fs = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith('.txt'))
        if not fs: return {'error': 'No exports in that folder'}
        return P.analyze(P.merge_texts([P.read_file(f) for f in fs]), 'Session ' + os.path.basename(folder))
    def ae_pick_session(self):
        start = os.path.join(self.ae.data_dir, 'sessions')
        res = self.win.create_file_dialog(webview.FileDialog.FOLDER, directory=start if os.path.isdir(start) else '')
        if not res: return None
        return self.ae_analyze(res if isinstance(res, str) else res[0])
    def ae_pick_folder(self):
        res = self.win.create_file_dialog(webview.FileDialog.FOLDER)
        if res: self.ae_cfg['folder'] = res if isinstance(res, str) else res[0]; save_settings(self.s)
        return self.ae_cfg.get('folder')
    def info(self): return {'app': APP, 'version': VERSION, 'seen_disclaimer': self.s.get('seen_disclaimer', False),
                            'recent': [r for r in self.s.get('recent', []) if os.path.exists(r)][:10]}
    def ack_disclaimer(self): self.s['seen_disclaimer'] = True; save_settings(self.s); return True
    def _remember(self, paths):
        r = [p for p in paths] + [p for p in self.s.get('recent', []) if p not in paths]
        self.s['recent'] = r[:10]; save_settings(self.s)
    def pick_paths(self):
        res = self.win.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True,
                                          file_types=('Kathana chat logs (*.txt)', 'All files (*.*)'))
        return list(res or [])
    def pick_files(self):
        res = self.win.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=True,
                                          file_types=('Kathana chat logs (*.txt)', 'All files (*.*)'))
        return self.open_paths(list(res or []))
    def open_paths(self, paths):
        out = []
        for p in paths:
            try: out.append(P.analyze_file(p))
            except Exception as e: out.append({'name': os.path.basename(p), 'error': str(e)})
        if paths: self._remember(paths)
        return out
    def analyze_text(self, name, text): return P.analyze(text, os.path.splitext(name)[0])
    def merge_texts(self, name, texts): return P.analyze(P.merge_texts(texts), name)
    def merge_paths(self, paths):
        return P.analyze(P.merge_texts([P.read_file(p) for p in paths]),
                         ' + '.join(os.path.splitext(os.path.basename(p))[0] for p in paths))
    def save_report(self, html, suggested):
        res = self.win.create_file_dialog(webview.FileDialog.SAVE, save_filename=suggested,
                                          file_types=('HTML report (*.html)',))
        if not res: return ''
        path = res if isinstance(res, str) else res[0]
        with open(path, 'w', encoding='utf-8') as f: f.write(html)
        return path

def _bring_front(win):
    try:
        win.show(); win.restore()
        import ctypes
        h = int(win.native.Handle.ToInt64())
        ctypes.windll.user32.keybd_event(0x12, 0, 0, 0); ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)
        ctypes.windll.user32.SetForegroundWindow(h)
    except Exception:
        log.exception('bring to front failed')

def main():
    diag.setup('KathanaLogAnalyzer', VERSION)
    holder = {}
    if not diag.single_instance('ARCWorksPH.KathanaLogAnalyzer', lambda: holder.get('win') and _bring_front(holder['win'])):
        return
    api = Api()
    api.win = holder['win'] = webview.create_window(f'{APP} {VERSION}', os.path.join(BASE, 'ui', 'index.html'),
                                    js_api=api, width=1360, height=880, min_size=(1000, 680), background_color='#0b0f1a')
    def hwnd():
        try: return int(api.win.native.Handle.ToInt64())
        except Exception: return None
    try: api.win.events.shown += lambda: diag.watchdog(hwnd)
    except Exception: log.exception('events')
    try:
        webview.start(gui='edgechromium' if sys.platform == 'win32' else None)
    except Exception:
        log.exception('webview crashed')
    finally:
        try:
            api.ae.stop()
            if api.hk: api.hk.stop()
            save_settings(api.s)
        except Exception: pass
        diag.hard_exit(0)

if __name__ == '__main__':
    main()
