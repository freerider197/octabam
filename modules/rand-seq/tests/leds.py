import sys, subprocess, pathlib
sys.path.insert(0, __import__("os").path.dirname(__file__))
from rt import *
sys.path.insert(0, str(ROOT / "tools/panel"))
from panel_link import PanelLink
def leds(r):
    p = PanelLink(); p.feed((r["dir"] / "panel.a").read_bytes())
    return p.led_bits()
def runl(name, s):
    return run(name, s, extra=["--serial-out", str(HERE / "rt" / name / "panel")])
