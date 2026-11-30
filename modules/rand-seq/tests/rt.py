#!/usr/bin/env python3
"""Emulator scenario runner for RANDOMIZE (modules/rand-seq): scripted panel input on the built image
(out/mainos_bus.bin, or RT_IMG) with the empty test project made by make_project.py; dumps the MIDI track
record, the Part, MIDI OUT and (leds.py) the front-panel stream. Used by the sc_*.py batches; see README.md."""
import concurrent.futures as cf
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
HERE = pathlib.Path(os.environ.get("RT_OUT", ROOT / "out/rand-seq-tests"))
EMU = ROOT / "out/emu/ot_emu"
IMG = pathlib.Path(os.environ.get("RT_IMG", ROOT / "out/mainos_bus.bin"))
B = 0x400e21e0
CS1P = 0x1001614e
PAT, MREC, MSTR = 0x8ed8, 0x48d0, 0x8b0
FR_MS = 16 / 44100 * 1000

K = dict(YES=0x31, NO=0x32, MIDI=0x35, FUNC=0x2d, SRC=0x22, AMP=0x23, LFO=0x24, FX1=0x25, FX2=0x26,
         PLAY=0x28, STOP=0x27, REC=0x29, PATTERN=0x2e, BANK=0x2f, PAGE=0x1b, UP=0x33, DOWN=0x20, LEFT=0x34, RIGHT=0x21)


class Script:
    def __init__(self):
        self.t, self.lines = 0, []

    def at(self, gap, line):
        self.t += gap
        self.lines.append(f"{self.t} {line}")
        return self

    def key(self, code, gap=400, hold=100):
        return self.at(gap, f"key {code:#x} down").at(hold, f"key {code:#x} up")

    def combo(self, mod, code, gap=400):
        return self.at(gap, f"key {mod:#x} down").at(150, f"key {code:#x} down").at(100, f"key {code:#x} up").at(150, f"key {mod:#x} up")

    def hold_enc(self, code, enc, d, gap=400):
        return self.at(gap, f"key {code:#x} down").at(250, f"enc {enc} {d}").at(250, f"key {code:#x} up")

    def enc(self, n, d, gap=400):
        return self.at(gap, f"enc {n} {d}")

    def push(self, slot, gap=400):          # CTRL2 knob push: key 0x38 + slot
        return self.key(0x38 + slot, gap)

    def trig(self, step, gap=300):          # trig key 1..16
        return self.key(step - 1, gap)

    def wait(self, ms):
        self.t += ms
        return self


def base(track=1):
    s = Script()
    s.key(K["YES"], 300)                    # date dialog
    s.key(K["MIDI"], 600)
    s.key(0x10 + track - 1, 400)
    s.combo(K["FUNC"], K["SRC"], 400)       # MIDI NOTE SETUP: CHAN 1
    s.enc(0, 4, 500).push(0, 400)
    s.key(K["NO"], 400)
    s.key(K["FX2"], 400)
    return s


# CTRL2 slots: 0 SCL, 1 UNDO, 2 RST, 3 RND, 4 PIT, 5 LEN+
def rnd(s, pct):  return s.enc(3, pct // 2)
def pit(s, st):   return s.enc(4, st)
def lenp(s, pct): return s.enc(5, pct // 2)
def undo(s):      return s.enc(1, -3, 500)
def redo(s):      return s.enc(1, 3, 500)


def run(name, s, card="rig.img", extra=()):
    out = HERE / "rt" / name
    out.mkdir(parents=True, exist_ok=True)
    s.at(800, "quit")
    (out / "s.txt").write_text("\n".join(s.lines) + "\n")
    shutil.copy2(HERE / card, out / "card.img")
    dumps = {}
    for p in range(2):
        dumps[f"pat{p}"] = (B + p * PAT + MREC, 2 * MSTR)
        dumps[f"cs1pat{p}"] = (CS1P + p * PAT + MREC, 2 * MSTR)
    dumps["part"] = (B + 0x8f162, 64)
    dumps["ui"] = (0x100b14cc, 8)
    spec = ";".join(f"{a},{l}={out / (k + '.bin')}" for k, (a, l) in dumps.items())
    cmd = [str(EMU), "--image", str(IMG), "--card", str(out / "card.img"), "--set", "OCTABAM", "--project", "RIG",
           "--load-ms", "90000", "--live-script", str(out / "s.txt"), "--lcd", str(out / "lcd.bin"),
           "--midi-out", str(out / "midi.bin"), "--mem-dump", spec, *extra]
    log = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT).stdout
    (out / "log.txt").write_text(log)
    ok = "ended on quit" in log
    bad = [l for l in log.splitlines() if any(w in l.lower() for w in ("exception", "illegal", "fatal", "halted", "stopped before"))]
    r = {k: (out / (k + ".bin")).read_bytes() for k in dumps}
    r["ok"] = ok and not bad
    r["bad"] = bad[:3]
    r["dir"] = out
    return r


def rec(r, pat=0, trk=0, cs1=False):
    d = r[("cs1pat" if cs1 else "pat") + str(pat)]
    return d[trk * MSTR:(trk + 1) * MSTR]


def trigs(d, n=64):
    m = int.from_bytes(d[0:8], "big")
    out = []
    for s in range(n):
        if (m >> s) & 1:
            lk = d[0x30 + s * 32:0x30 + s * 32 + 32]
            out.append(f"{s + 1}:{lk[0] if lk[0] != 255 else '-'}/{lk[2] if lk[2] != 255 else '-'}")
    return out


def tstr(d, n=64):
    return " ".join(trigs(d, n)) or "(none)"


def midi_events(r):
    p = r["dir"] / "midi.bin.frames"
    ev, status, buf = [], None, []
    if not p.exists():
        return ev
    for line in p.read_text().splitlines():
        parts = line.split()
        f = int(parts[0])
        for b in parts[1:]:
            b = int(b, 16)
            if b & 0x80:
                status, buf = b, []
                continue
            buf.append(b)
            if len(buf) == 2:
                ev.append((f, status, buf[0], buf[1]))
                buf = []
    return ev


def hung_notes(ev):
    held = {}
    for f, st, n, v in ev:
        if st & 0xf0 == 0x90 and v:
            held[n] = held.get(n, 0) + 1
        elif st & 0xf0 in (0x80, 0x90):
            held[n] = max(0, held.get(n, 0) - 1)
    return {n: c for n, c in held.items() if c}


def png(r, name="screen.png"):
    subprocess.run([str(ROOT / ".venv/bin/python3"), str(ROOT / "tools/emu/lcd_view.py"), str(r["dir"] / "lcd.bin"),
                    "--png", str(r["dir"] / name)], capture_output=True)
    return r["dir"] / name
