import os, sys, tempfile, time
from datetime import datetime as D, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import autoexport as A

def test_rel_coords_roundtrip_and_move():
    c = (100, 50, 1600, 900); r = A.to_rel(900, 500, c)
    assert r == (0.5, 0.5) and A.to_abs(r, c) == (900, 500)
    assert A.to_abs(r, (2020, 0, 1600, 900)) == (2820, 450)  # window moved to monitor 2

def test_new_file_detection():
    d = tempfile.mkdtemp(); old = os.path.join(d, '2026_11_2_6.txt'); open(old, 'w').write('x')
    before = A.list_txt(d); t0 = time.time(); time.sleep(0.05)
    assert A.find_new_file(before, A.list_txt(d), t0) is None
    new = os.path.join(d, '2026_11_2_7.txt'); open(new, 'w').write('y'); os.utime(new, (t0 + 2, t0 + 2))
    assert A.find_new_file(before, A.list_txt(d), t0) == new
    os.utime(old, (t0 + 5, t0 + 5))  # game re-used an old slot -> newest mtime wins
    assert A.find_new_file(before, A.list_txt(d), t0) == old

def test_ts_range_and_fresh():
    o, n = A.ts_range('[ChatLog]\nYou earned 5 Prana (20261102,11:33:40)\nX (20261102,11:16:43)\nchat line')
    assert (o, n) == (D(2026, 11, 2, 11, 16, 43), D(2026, 11, 2, 11, 33, 40))
    assert A.fresh(n, n + timedelta(seconds=90)) and not A.fresh(n, n + timedelta(minutes=5)) and not A.fresh(None, n)

def test_gap_check():
    t = lambda h, m: D(2026, 11, 2, h, m)
    assert A.coverage([(t(10, 0), t(10, 37)), (t(10, 25), t(10, 42))])['gaps'] == []
    g = A.coverage([(t(11, 16), t(11, 33)), (t(11, 50), t(12, 18))])['gaps']
    assert len(g) == 1 and g[0][2] == 17 * 60

def test_hour1_real_coverage():
    D_ = os.path.join(os.path.dirname(__file__), '..', '..', 'samples', 'hour1')
    fs = [os.path.join(D_, '2026_11_2_%d.txt' % i) for i in (6, 0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12)]
    if not all(os.path.exists(f) for f in fs): return
    c = A.coverage([A.ts_range(open(f, encoding='utf-8', errors='replace').read()) for f in fs])
    assert len(c['gaps']) == 1 and int(c['gaps'][0][2]) == 985  # 11:33:40 -> 11:50:05
