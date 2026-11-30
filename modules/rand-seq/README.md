# `rand-seq` — RANDOMIZE

Jack's Digitone randomizer (rand-seq 5.2, `freerider197/digitone-jack`) on the
Octatrack's MIDI tracks. The MIDI CONTROL 2 page (FX2 key on a MIDI track) stops
being CC5..CC10 and becomes six randomizer knobs, for every MIDI track:

| knob | name | turn | push |
|---|---|---|---|
| A | SCL | scale for PIT: OFF, MAJ, MIN, DOR, LYD, MIX, HMI, PMA, PMI, BLU (4 counts a step) | scale OFF |
| B | UNDO | left = undo, right = redo, through the last 8 RND / PIT / LEN+ pushes of the track (3 counts a step, 0.15 s apart, a change of direction starts over); the knob points at where you are out of 8, updated after every push, as on the Digitone; the value reads `n/m` | undo (FUNC + push too) |
| C | RST | the Digitone's spring switch (its LFO.T-style picture): a firm turn right (12 counts, a pause over 0.5 s starts over, a left turn does nothing) throws it -- RND, PIT, LEN+ to 0, note memory and undo gone, every trig of the track removed; it springs back after ~0.3 s. SCL stays. Not undoable | — |
| D | RND | 0..100 % of the track length, steps of 2 % | clear the track's trigs and place that many at random; a new trig takes the note remembered for its step |
| E | PIT | 0..24 semitones | every step (trig or not) gets a new note within ±PIT of the NOTE page's NOTE; trigs get it as a NOTE lock |
| F | LEN+ | 0..100 % of the trigs, steps of 2 % | exactly that share, at random, gets a LEN lock 1/6 step to 4 steps longer than its original; at 0 % a push puts back every length LEN+ set |

PIT as on the Digitone: never below MIDI 24, the top of the range 1.6× as
likely as the bottom, with a scale the root / fifth / third pull most and the
NOTE itself comes back about one note in ten; a trig's chord (NOT2..NOT4, its
locks or the Part's) moves in scale steps and stays in key (written as NOT2..4
locks). Steps with a trigless trig are left alone by RND.

A NOTE or NOT2..4 lock is written only where it differs from the track's own value (the Part's NOTE /
NOT2..4); where it would not, the step is left unlocked. On the OT a lock makes the trig blink green, so after
RND alone no trig blinks, and after PIT only the trigs whose note differs from NOTE do (OCTAJACK24 wrote the
remembered default note back as a lock on a second RND push).

## Where things live

- The six knob values are the track's CC5..CC10 value bytes in the Part,
  stored scaled to 0..127 so the stock knob points right: saved with the
  project, per Part, like any knob. The track's CONTROL 2 enable byte is
  cleared on every touch, so CC5..CC10 are never sent.
- Trigs and locks: the stock MIDI track record of the UI's pattern
  (`pattern + 0x48d0 + 0x8b0·track`), written to bank RAM and its CS1 copy as
  the stock trig writer does, then the stock edited flags and the track
  refresh (`0x4009da20`). A removed trig's locks are cleared with it.
- The note memory, the LEN+ memory and the undo history are RAM (348 KB
  .bss), per track, set up on first use (the unit's .bss is not cleared at
  boot) and gone at power-off. Changing pattern or bank drops that track's
  undo history and LEN+ memory; the note memory stays.

## Undo

A push stores, per step, the fields and lock bytes it changed, before and
after. UNDO puts a value back only while it is still what the push wrote; redo
the other way round. So whatever was edited since -- a trig or lock by hand, a
pasted trig, page, track or pattern -- is left alone, and a step the push
never wrote (a trig added by hand after PIT) is never touched. Redo re-applies
the push to the steps that are still as the undo left them.

## Hooks

| site | what |
|---|---|
| `0x40055304` (knob handler `0x40055008`, MIDI branch) | a CONTROL 2 turn goes to `rs_turn`; the stock tail `0x40055430` shows the value and redraws |
| `0x4004ed6a` (knob push `0x4004ecfc`, a press) | a CONTROL 2 push on a MIDI track goes to `rs_push` (FUNC + push, stock's CC on/off, too) |
| `0x40050986` (p-lock editor, MIDI branch) | with a trig held in GRID RECORDING, a CONTROL 2 knob records nothing |
| descriptor `0x400d444e` | names (poke), the plain knob renderer `0x400479b4` for all six (poke), six value formatters (SymbolRef) |

`randseq.c` is the source; `generate.py` compiles it (`m68k-elf-gcc`,
`-mcpu=5475`) to the checked-in `randseq.s` with `hooks.s` appended, and
`generate.py --check` reports drift.

## Refresh

Every edit rebuilds the per-step lock map `0x400339d8` (what the trig LEDs blink green from: a trig with locks, as
stock's lock writers do; OCTAJACK23 lacked it). After a push the module runs the stock knob handler's tail itself (track
sync `0x4009da20` for both indices, page redraw `0x4004d948`, `0x4007e998`,
the trig LED pass `0x40044920`). Without the LED pass (OCTAJACK22) the trig
LEDs in GRID RECORDING kept the old trigs until the next knob turn.

## Tested

Under the port only (`ot_emu`, the jack-mix-21 image, an empty project made by
the firmware's own CREATE EMPTY PROJECT, 29 Nov 2026), through panel keys and
knobs, bank RAM and its CS1 copy compared after every run (identical in all):

- in GRID RECORDING the trig LEDs over 1.5 s after each action match the stock rule (red = trig, green blinking = trig with locks, compared with a hand-locked trig), 11 cases; and match the trigs right after every push, turn, undo, redo, RST, track switch and push while playing (panel stream decoded, 12 cases);
- the page draws the six names, knobs and the RST switch (off; thrown and back after ~0.3 s), and the UNDO knob follows every push; turns set SCL / RND / PIT / LEN+
  and keep CC5..CC10 off;
- RND 50 % placed 8 of 16 steps (16 of 32 on a 32-step pattern); PIT 12 put
  notes 36..60 around C3; SCL MIN + PIT + RND gave every trig a remembered
  note in C minor; MAJ + a NOT2 chord kept both chord notes in key; LEN+ 50 %
  lengthened exactly half the trigs; repeated RND pushes keep each step's
  remembered note;
- by hand: a trig added after RND gets PIT's note and survives undoing PIT and
  RND; a trig added after PIT, with a VEL lock, survives undoing PIT; a trig
  removed after RND stays removed through undo; a hand NOTE lock is remembered
  by RND; a hand LEN edit survives LEN+ at 0 %;
- stock copy / paste: pattern A01 -> A02 (then PIT and undo on A02 only, A01's
  history dropped on the switch), track T1 -> T2 (T1 and T2 keep separate
  histories), trig copy / paste, page 1 -> page 2 on a 32-step pattern; undo
  after a paste leaves the pasted data as pasted;
- RST removed every trig and lock and kept SCL; a held trig in GRID
  RECORDING recorded no lock; the NOTE page (VEL) and an audio track's FX2
  page still took their knobs as stock;
- pushes while playing (RND, PIT, LEN+, undo, redo, RST): 21 notes out, no
  note left hanging; MIDI OUT on channel 1 played the randomized steps with
  the right notes and lengths (LEN 6 = 125 ms, LEN 12 = 250 ms at 120 BPM);
- a power cycle (CS1 carried over, the firmware's own power-up load): trigs,
  notes and the six knob values came back identical.

Seen in the port, stock behaviour: a new trig on a MIDI track ends the
previous trig's notes, so LEN+ is heard only where the next trig is further
away than the new length.

Not tested: a unit (knob feel, counts per step, DIN MIDI timing under load);
SAVE PROJECT / RELOAD to the card (the values are Part bytes written as the
stock knob writes them, so this is inferred).
