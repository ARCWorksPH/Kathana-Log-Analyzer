# -*- mode: python ; coding: utf-8 -*-
# PyInstaller ONE-DIR spec (1.1.1). One-dir = no unpacking to %TEMP%\_MEI* on every launch:
# much faster start, no leftover temp folders, Defender scans the files once instead of every run.
a = Analysis(['main.py'], pathex=[], binaries=[],
    datas=[('icon.ico', '.'), ('ui', 'ui')],
    hiddenimports=['webview', 'webview.platforms.edgechromium', 'diag', 'kla_parser', 'autoexport'],
    hookspath=[], runtime_hooks=[], excludes=['tests', 'tkinter'], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='KathanaLogAnalyzer',
    debug=False, strip=False, upx=False, console=False, icon='icon.ico')
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='KathanaLogAnalyzer')
