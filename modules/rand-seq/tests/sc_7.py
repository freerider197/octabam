import concurrent.futures as cf, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from rt import *
def three():
    s = base(); rnd(s, 50); s.push(3, 500); pit(s, 12); s.push(4, 500); lenp(s, 50); s.push(5, 500); return s
def v1(): return three()
def v2(): s = three(); s.enc(1, -3, 500); return s
def v3(): s = three(); s.enc(2, 12, 500); s.at(150, "quit"); return s
def v4(): s = three(); s.enc(2, 12, 500); s.wait(700); return s
def v5(): s = three(); s.enc(2, 5, 500); s.enc(2, 5, 900); return s      # two half turns 0.9 s apart: no reset
jobs = dict(v1=v1, v2=v2, v3=v3, v4=v4, v5=v5)
with cf.ThreadPoolExecutor(5) as ex:
    res = dict(zip(jobs, ex.map(lambda kv: run("v_" + kv[0], kv[1]()), jobs.items())))
for k, r in res.items():
    print(k, r["ok"], tstr(rec(r))[:70], png(r))
