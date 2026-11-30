#!/usr/bin/env python3
"""Batch 2: copy / paste, field-exact undo, track independence, pushes while playing."""
import concurrent.futures as cf
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from rt import *  # noqa

def pre():
    s = base(); rnd(s, 50); s.push(3, 500)
    return s
_r0 = run("r0_rnd2", pre())
_t0 = [int(x.split(":")[0]) for x in trigs(rec(_r0))]
_em = [s for s in range(1, 17) if s not in _t0]
E1, E2, F1 = _em[0], _em[1], _t0[0]
print("r0:", tstr(rec(_r0)), "E1 E2 F1 =", E1, E2, F1)

def s6():   # pattern copy A01 -> A02, PIT on A02, undo, back to A01, undo
    s = pre(); s.combo(K["FUNC"], K["REC"])
    s.combo(K["PATTERN"], 0x01, 600); s.wait(600); s.combo(K["FUNC"], K["STOP"])
    pit(s, 12); s.push(4, 500); undo(s)
    s.combo(K["PATTERN"], 0x00, 600); s.wait(600); undo(s); return s
def s6b():  # same, PIT on A02 kept (no undo), then back to A01 and PIT there
    s = pre(); s.combo(K["FUNC"], K["REC"])
    s.combo(K["PATTERN"], 0x01, 600); s.wait(600); s.combo(K["FUNC"], K["STOP"])
    pit(s, 12); s.push(4, 500)
    s.combo(K["PATTERN"], 0x00, 600); s.wait(600); s.push(4, 500); return s
def s7():   # track copy T1 -> T2 (grid rec), PIT on T2, undo on T2; T1, undo on T1
    s = pre(); s.key(K["REC"]); s.combo(K["FUNC"], K["REC"]); s.key(0x11, 500); s.combo(K["FUNC"], K["STOP"])
    s.key(K["REC"]); s.key(K["FX2"]); pit(s, 12); s.push(4, 500); undo(s)
    s.key(0x10, 500); s.key(K["FX2"]); undo(s); return s
def s7b():  # track copy, PIT on T2 kept
    s = pre(); s.key(K["REC"]); s.combo(K["FUNC"], K["REC"]); s.key(0x11, 500); s.combo(K["FUNC"], K["STOP"])
    s.key(K["REC"]); s.key(K["FX2"]); pit(s, 12); s.push(4, 500); return s
def s8():   # PIT, then trig copy F1 -> E1 (grid rec), then undo PIT: the pasted trig stays
    s = pre(); pit(s, 12); s.push(4, 500)
    s.key(K["REC"]); s.at(400, f"key {F1 - 1:#x} down").at(250, f"key {K['REC']:#x} down").at(100, f"key {K['REC']:#x} up").at(150, f"key {F1 - 1:#x} up")
    s.at(400, f"key {E1 - 1:#x} down").at(250, f"key {K['STOP']:#x} down").at(100, f"key {K['STOP']:#x} up").at(150, f"key {E1 - 1:#x} up")
    s.key(K["REC"]); s.key(K["FX2"]); undo(s); return s
def s8b():  # PIT, hand trig on E2 with VEL lock, undo PIT: E2 trig and its VEL lock stay
    s = pre(); pit(s, 12); s.push(4, 500)
    s.key(K["SRC"]); s.key(K["REC"]).trig(E2); s.hold_enc(E2 - 1, 1, -20); s.key(K["REC"])
    s.key(K["FX2"]); undo(s); return s
def s10():  # RND on T1, RND on T2, back to T1, undo: T1 undone, T2 kept
    s = pre(); s.key(0x11, 500); s.key(K["FX2"]); rnd(s, 50); s.push(3, 500)
    s.key(0x10, 500); s.key(K["FX2"]); undo(s); return s
def s11():  # pushes while playing: RND, PIT, LEN+, undo, redo, RST, RND; then stop
    s = base(); rnd(s, 50); pit(s, 12); lenp(s, 50)
    s.key(K["PLAY"], 500)
    for slot in (3, 4, 5, 3, 4): s.push(slot, 700)
    undo(s); undo(s); redo(s); s.enc(2, 30, 600); s.push(3, 700); s.push(4, 600)
    s.wait(1500); s.key(K["STOP"], 300); s.wait(800); return s

jobs = dict(s6=s6, s6b=s6b, s7=s7, s7b=s7b, s8=s8, s8b=s8b, s10=s10, s11=s11)
with cf.ThreadPoolExecutor(8) as ex:
    res = dict(zip(jobs, ex.map(lambda kv: run(kv[0], kv[1]()), jobs.items())))
for k, r in res.items():
    ok = f"ok={r['ok']} cs1={r['pat0'] == r['cs1pat0'] and r['pat1'] == r['cs1pat1']}"
    print(f"{k:4s} {ok} ui(track,part,pat)={r['ui'][0]},{r['ui'][3]},{r['ui'][4]}", *r["bad"])
    print("     A01 T1:", tstr(rec(r, 0, 0)))
    if k in ("s6", "s6b"): print("     A02 T1:", tstr(rec(r, 1, 0)))
    if k in ("s7", "s7b", "s10"): print("     A01 T2:", tstr(rec(r, 0, 1)))
    if k == "s8b":
        d = rec(r); lk = d[0x30 + (E2 - 1) * 32:0x30 + E2 * 32]; print("     step", E2, "VEL lock", lk[1])
    if k == "s11":
        ev = midi_events(r); print("     midi notes on:", sum(1 for e in ev if e[1] & 0xf0 == 0x90 and e[3]), "hung:", hung_notes(ev))
