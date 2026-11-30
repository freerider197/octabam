import sys, concurrent.futures as cf
sys.path.insert(0, __import__("os").path.dirname(__file__))
from leds import *
def expected(d):                     # trig LEDs rows 0-3: step s -> row (s-1)//4, bit 2*((s-1)%4)  (from stock hand trigs)
    m = int.from_bytes(d[0:8], "big"); rows = [0, 0, 0, 0]
    for s in range(16):
        if (m >> s) & 1: rows[s // 4] |= 1 << (2 * (s % 4))
    return rows
def g(): s = base(); s.key(K["REC"]); rnd(s, 50); pit(s, 12); lenp(s, 50); return s
def p(s, slot): return s.push(slot, 500)
cases = {
    "rnd":        lambda: p(g(), 3),
    "rnd_undo_p": lambda: p(p(g(), 3), 1),
    "rnd_undo_t": lambda: undo(p(g(), 3)),
    "redo_t":     lambda: redo(p(p(g(), 3), 1)),
    "rst":        lambda: p(g(), 3).enc(2, 12, 500),
    "scl_push":   lambda: p(p(g(), 3), 0),
    "lenp":       lambda: p(p(g(), 3), 5),
    "pit":        lambda: p(p(g(), 3), 4),
    "rnd_twice":  lambda: p(p(g(), 3), 3),
    "undo_twice": lambda: p(p(p(p(g(), 3), 3), 1), 1),
    "track_sw":   lambda: p(g(), 3).key(0x11, 500).key(0x10, 500),
    "playing":    lambda: p(g().key(K["PLAY"], 500), 3).wait(1200).key(K["STOP"], 300),
}
with cf.ThreadPoolExecutor(6) as ex:
    res = dict(zip(cases, ex.map(lambda kv: runl("E_" + kv[0], kv[1]()), cases.items())))
bad = 0
for k, r in res.items():
    pl = PanelLink(); pl.feed((r["dir"] / "panel.a").read_bytes())
    got = [pl.led_rows.get(i, 0) for i in range(4)]; exp = expected(rec(r))
    ok = got == exp and r["ok"]
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} {k:11s} trigs {tstr(rec(r))[:48]:48s} leds {[hex(x) for x in got]} expected {[hex(x) for x in exp]}")
print("failures:", bad)
