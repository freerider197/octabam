# RANDOMIZE emulator scenarios

What was used to test `modules/rand-seq` before each flash (29-30 Nov 2026). They drive the real
firmware under the port (`out/emu/ot_emu`) through panel keys and knobs, on the image `make bus` / `make check`
leaves in `out/mainos_bus.bin` (or `RT_IMG=<image>`), and print one line per case.

```bash
make bus REMIX=jack-mix-24                                   # the image to test
.venv/bin/python3 modules/rand-seq/tests/make_project.py     # once: the empty test project (firmware-made, kept in out/)
python3 modules/rand-seq/tests/sc_1.py    # hand edits vs RND / PIT / LEN+ / undo, note memory
python3 modules/rand-seq/tests/sc_2.py    # pattern / track / trig copy-paste, track independence, pushes while playing
python3 modules/rand-seq/tests/sc_5.py    # 32-step pattern, page copy-paste, undo after a paste
python3 modules/rand-seq/tests/sc_7.py    # screenshots: UNDO knob after pushes, RST switch thrown / sprung back
python3 modules/rand-seq/tests/sc_11.py   # trig LEDs right after every action (GRID RECORDING)
python3 modules/rand-seq/tests/sc_13.py   # trig LED colours over 1.5 s vs the stock rule (red trig, green blink = locks)
OT_PROJECT=out/rand-seq-tests/proj make check REMIX=jack-mix-24   # make check with no project SKIPs
```

- `rt.py`: the runner (`base()` = date dialog, MIDI mode, T1, CHAN 1, CONTROL 2 page; `push(slot)`, `enc`,
  `trig`, `combo`; results under `out/rand-seq-tests/rt/<case>/`: dumps, `screen.png` via `png()`, MIDI OUT frames).
- `leds.py`: `--serial-out` capture of the panel link, decoded with `tools/panel/panel_link.PanelLink`.
  Trig keys are LED rows 0-3: step s -> row (s-1)//4, bit 2*((s-1)%4) red, +1 green; lit only in GRID RECORDING;
  rows are re-sent only on change, so look at changes after the action (sc_13 runs each case twice).
- The random results move whenever the code's timing moves (the dice are seeded from the timer): compare
  behaviour, not exact notes. `sc_2` picks its step numbers from a fresh RND run for that reason.

Hardware-only: knob feel and counts per step, DIN MIDI timing under load.
