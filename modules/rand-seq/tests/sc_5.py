import concurrent.futures as cf, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from rt import *
def len32(s):
    s.combo(K["FUNC"], K["PAGE"]); s.wait(300); s.enc(6, 16, 500); s.key(K["NO"], 400); return s
def pagecopy(s):   # grid rec: copy page 1, go to page 2, paste
    s.key(K["REC"]); s.combo(K["PAGE"], K["REC"]); s.key(K["PAGE"], 500); s.combo(K["PAGE"], K["STOP"]); s.key(K["REC"]); s.key(K["FX2"]); return s
def s9():  s = len32(base()); rnd(s, 50); s.push(3, 500); pit(s, 12); s.push(4, 500); return s
def s9b(): return pagecopy(s9())
def s9c(): s = pagecopy(s9()); undo(s); return s
def p1():  s = base(); s.enc(0, 8); rnd(s, 50); pit(s, 12); lenp(s, 40); s.push(3, 500); s.push(4, 500); return s
jobs = dict(s9=s9, s9b=s9b, s9c=s9c)
with cf.ThreadPoolExecutor(4) as ex:
    futs = {k: ex.submit(run, k, f()) for k, f in jobs.items()}
    futs["p1"] = ex.submit(run, "p1", p1(), "rig.img", ["--mem-dump-extra"] if False else [])
    res = {k: f.result() for k, f in futs.items()}
for k in ("s9", "s9b", "s9c"):
    r = res[k]; d = rec(r)
    print(k, r["ok"], "cs1", r["pat0"] == r["cs1pat0"], "\n   p1:", tstr(d, 16), "\n   p2:", " ".join(x for x in trigs(d, 32) if int(x.split(':')[0]) > 16))
r = res["p1"]; print("p1", r["ok"], tstr(rec(r)), "| part CC5..10", list(r["part"][24:30]))
