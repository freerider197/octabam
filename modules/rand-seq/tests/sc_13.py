import sys, concurrent.futures as cf
sys.path.insert(0, __import__("os").path.dirname(__file__))
from leds import *
def tails(r, rpre):
    pre = (rpre["dir"] / "panel.a").read_bytes(); full = (r["dir"] / "panel.a").read_bytes()
    assert full[:len(pre)] == pre, "streams diverge"
    pl = PanelLink(); pl.feed(pre)                       # the state right after the final action (+300 ms)
    seq = {i: [pl.led_rows.get(i, 0)] for i in range(4)}; orig = pl._message
    def m(msg):
        orig(msg)
        if 0x20 <= msg[0] <= 0x23: seq[msg[0] & 0xf].append(msg[1])
    pl._message = m; pl.feed(full[len(pre):])            # and every change in the next 1.5 s
    return seq
def classify(t):
    out = {}
    for s in range(16):
        row, k = s // 4, s % 4; vals = t[row]
        red = [(v >> (2 * k)) & 1 for v in vals]; grn = [(v >> (2 * k + 1)) & 1 for v in vals]
        out[s + 1] = ("R" if all(red) else ("r" if any(red) else "-")) + ("G" if all(grn) else ("g" if any(grn) else "-"))
    return out
def expect(d):
    m = int.from_bytes(d[0:8], "big"); lo = int.from_bytes(d[16:24], "big"); out = {}
    for s in range(16):
        locked = any(x != 0xff for x in d[0x30 + s * 32:0x50 + s * 32])
        if (m >> s) & 1: out[s + 1] = "Rg" if locked else "R-"
        elif (lo >> s) & 1: out[s + 1] = "-G"
        else: out[s + 1] = "--"
    return out
def g(): s = base(); s.key(K["REC"]); return s
def W(s): return s
cases = {
  "stock_lock": lambda: W(g().trig(2).trig(5).key(K["SRC"]).hold_enc(4, 0, 5).key(K["FX2"])),
  "rnd_nomem":  lambda: W(rnd(g(), 50).push(3, 500)),
  "rnd_rnd":    lambda: W(rnd(g(), 50).push(3, 500).push(3, 500)),             # RND twice, PIT never touched
  "rnd_x3":     lambda: W(rnd(g(), 50).push(3, 500).push(3, 500).push(3, 500)),
  "pit_rnd":    lambda: W(rnd(pit(g(), 12).push(4, 500), 50).push(3, 500)),
  "rnd_pit":    lambda: W(pit(rnd(g(), 50).push(3, 500), 12).push(4, 500)),
  "pit_rnd2":   lambda: W(rnd(pit(g(), 12).push(4, 500), 50).push(3, 500).push(3, 500)),
  "lenp":       lambda: W(lenp(rnd(g(), 50).push(3, 500), 50).push(5, 500)),
  "undo_push":  lambda: W(pit(rnd(g(), 50).push(3, 500), 12).push(4, 500).push(1, 500)),
  "undo_turn":  lambda: W(undo(pit(rnd(g(), 50).push(3, 500), 12).push(4, 500))),
  "redo_turn":  lambda: W(redo(undo(pit(rnd(g(), 50).push(3, 500), 12).push(4, 500)))),
  "rst":        lambda: W(pit(rnd(g(), 50).push(3, 500), 12).push(4, 500).enc(2, 12, 500)),
  "rnd_after_rst": lambda: W(rnd(pit(rnd(g(), 50).push(3, 500), 12).push(4, 500).enc(2, 12, 500), 50).push(3, 600)),
}
def both(kv):
    k, f = kv
    return runl("C_" + k, f().wait(1500)), runl("Cp_" + k, f().at(300, "quit"))
with cf.ThreadPoolExecutor(6) as ex:
    out = dict(zip(cases, ex.map(both, cases.items())))
res = {k: v[0] for k, v in out.items()}; pres = {k: v[1] for k, v in out.items()}
fails = 0
for k, r in res.items():
    got, exp = classify(tails(r, pres[k])), expect(rec(r))
    bad = {s: (got[s], exp[s]) for s in got if got[s] != exp[s]}
    d, part = rec(r), r["part"]
    stray = [s + 1 for s in range(16) for f in (0, 3, 4, 5) if d[0x30 + s * 32 + f] != 0xff and d[0x30 + s * 32 + f] == part[f]]
    rnd_only = "pit" not in k and "stock" not in k and k not in ("undo_push", "undo_turn", "redo_turn", "rst")
    notes = [s + 1 for s in range(16) if d[0x30 + s * 32] != 0xff]
    if stray: bad["lock equal to the Part value on steps"] = stray
    if rnd_only and notes: bad["NOTE locks with RND only on steps"] = notes
    fails += bool(bad) or not r["ok"]
    print(f"{'PASS' if not bad and r['ok'] else 'FAIL'} {k:13s} " + " ".join(f"{s}:{got[s]}" for s in range(1, 17)) + (f"  MISMATCH {bad}" if bad else ""))
print("failures:", fails)
