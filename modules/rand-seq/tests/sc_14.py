#!/usr/bin/env python3
"""RST: how much turning throws it (C_RST = 8 counts; a pause over 0.5 s or a left turn of 2+ starts over)."""
import sys, concurrent.futures as cf
sys.path.insert(0, __import__("os").path.dirname(__file__))
from rt import *
def pre(): s = base(); rnd(s, 50); s.push(3, 500); return s
def singles(s, n, gap=100):
    for _ in range(n): s.enc(2, 1, gap)
    return s
cases = {                      # name: (script, expect reset)
    "one_turn_7":   (lambda: pre().enc(2, 7, 500), False),
    "one_turn_8":   (lambda: pre().enc(2, 8, 500), True),
    "4_then_4":     (lambda: pre().enc(2, 4, 500).enc(2, 4, 300), True),
    "4_pause_4":    (lambda: pre().enc(2, 4, 500).enc(2, 4, 900), False),
    "6_left2_2":    (lambda: pre().enc(2, 6, 500).enc(2, -2, 150).enc(2, 2, 150), False),
    "singles_7":    (lambda: singles(pre(), 7), False),
    "singles_8":    (lambda: singles(pre(), 8), True),
    "left_20":      (lambda: pre().enc(2, -20, 500), False),
}
with cf.ThreadPoolExecutor(8) as ex:
    res = dict(zip(cases, ex.map(lambda kv: run("R_" + kv[0], kv[1][0]()), cases.items())))
fails = 0
for k, r in res.items():
    was_reset = not trigs(rec(r)); ok = r["ok"] and was_reset == cases[k][1]
    fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {k:12s} reset={was_reset} expected={cases[k][1]}")
print("failures:", fails)
