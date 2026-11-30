#!/usr/bin/env python3
"""Interaction scenarios, batch 1: hand edits vs RND / PIT / LEN+ and undo."""
import concurrent.futures as cf
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from rt import *  # noqa

def pre():                                       # the same RND push in every scenario
    s = base(); rnd(s, 50); s.push(3, 500)
    return s

r0 = run("r0_rnd", pre())
t0 = [int(x.split(":")[0]) for x in trigs(rec(r0))]
empty = [s for s in range(1, 17) if s not in t0]
print("r0 RND 50%:", tstr(rec(r0)), "| ok", r0["ok"])
e1, e2, f1 = empty[0], empty[1], t0[0]

def s1():   # hand trig after RND, PIT, then undo PIT, undo RND
    s = pre(); s.key(K["REC"]).trig(e1).key(K["REC"]); pit(s, 12); s.push(4, 500)
    undo(s); undo(s); return s
def s1b():  # same without the undos
    s = pre(); s.key(K["REC"]).trig(e1).key(K["REC"]); pit(s, 12); s.push(4, 500); return s
def s2():   # hand removal of an RND trig, then undo, then redo
    s = pre(); s.key(K["REC"]).trig(f1).key(K["REC"]); undo(s); redo(s); return s
def s2b():  # hand removal then undo only
    s = pre(); s.key(K["REC"]).trig(f1).key(K["REC"]); undo(s); return s
def s3():   # hand trig with a NOTE lock 60, then RND 100 %: the step keeps note 60
    s = base(); s.key(K["SRC"]); s.key(K["REC"]).trig(e1)
    s.hold_enc(e1 - 1, 0, 12)                    # NOTE 48 -> 60 on that trig
    s.key(K["REC"]); s.key(K["FX2"]); rnd(s, 100); s.push(3, 500); return s
def s4():   # LEN+ 100 %, a hand LEN edit on one trig, then LEN+ 0 %: hand edit stays, the rest go back
    s = pre(); lenp(s, 100); s.push(5, 500)
    s.key(K["SRC"]); s.key(K["REC"]); s.hold_enc(f1 - 1, 2, 30); s.key(K["REC"])
    s.key(K["FX2"]); lenp(s, -100); s.push(5, 500); return s
def s4b():
    s = pre(); lenp(s, 100); s.push(5, 500); return s
def s5():   # RND pushed again: notes of removed trigs remembered, new trigs take them (PIT first)
    s = base(); pit(s, 12); s.push(4, 500); rnd(s, 50); s.push(3, 500); s.push(3, 500); s.push(3, 500); return s
def s5b():
    s = base(); pit(s, 12); s.push(4, 500); rnd(s, 100); s.push(3, 500); return s

jobs = dict(s1=s1, s1b=s1b, s2=s2, s2b=s2b, s3=s3, s4=s4, s4b=s4b, s5=s5, s5b=s5b)
with cf.ThreadPoolExecutor(6) as ex:
    res = dict(zip(jobs, ex.map(lambda kv: run(kv[0], kv[1]()), jobs.items())))
for k, r in res.items():
    d = rec(r)
    print(f"{k:4s} ok={r['ok']} cs1={d == rec(r, cs1=True)} | {tstr(d)}", *r["bad"])
print("e1", e1, "f1", f1)
