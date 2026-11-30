"""RANDOMIZE -- Jack's Digitone randomizer (rand-seq 5.2) on the MIDI tracks' CONTROL 2 page.

One DRAM unit (randseq.c compiled to randseq.s by generate.py, plus hooks.s)
reached by three detours: the page-1 knob handler's MIDI branch
(0x40055304), the knob-push handler's press path (0x4004ed6a) and the p-lock
editor's MIDI branch (0x40050986). The MIDI CONTROL 2 descriptor (E
0x400d444e) gets the six names, the stock knob renderer 0x400479b4 for every
slot (the CC widget 0x40047bec draws OFF when the slot's CC is off, and the
randomizer keeps CC5..CC10 off) for SCL / RND / PIT / LEN+, its own widgets for
UNDO (the stock knob at the undo position) and RST (the Digitone's spring switch
picture), and its own value formatters (SymbolRef).

Measured under the port on OCTAJACK20 (29 Nov 2026, before this module):
the knob turn reaches 0x40055304 with d5 = slot, a4 = delta, a3 =
0x400d4486; a push reaches 0x4004ecfc, FUNC + push toggles the CC enable
bit at 0x4004ee58; the MIDI track record (trig mask +0x00, locks
+0x30 + 32*step, NOTE flat 0, LEN flat 2) and LEN = 1/6 step (MIDI OUT
timing). README.md has the design and what was tested.
"""

from remix.schema import Category, Detour, Kind, Linked, Module, Poke, Proof, SymbolRef

H = bytes.fromhex
E = 0x400d444e                                   # MIDI CONTROL 2 descriptor entry


def _name(s: str) -> bytes:
    return s.encode().ljust(6, b"\0")


_FMT = (("rs_f_scl", 0x4003c3e4), ("rs_f_undo", 0x4003c36c), ("rs_f_rst", 0x4003c2f8),
        ("rs_f_pct", 0x4003c284), ("rs_f_pit", 0x4003c20c), ("rs_f_pct", 0x4003c194))

MODULE = Module(
    name="rand-seq", key="RANDOMIZE", kind=Kind.CF_PATCH,
    category=Category.MACHINES, author="jack (freerider197)",
    author_url="https://github.com/freerider197/octabam",
    proof=Proof.PORT, proof_note="emulator only (29 Nov 2026): knobs, pushes, trigs, locks, undo and MIDI OUT; not on a unit",
    doc="MIDI CONTROL 2 becomes a one-push randomizer: SCL, UNDO, RST, RND, PIT, LEN+ (Jack's Digitone rand-seq 5.2).",
    linked=(Linked("randseq", "modules/rand-seq/randseq.s", cpu="5475", dram=True),),
    detours=(
        Detour(0x40055304, H("77b9100b14cf"), "randseq", "rs_knob_hook",
               "knob handler 0x40055008, MIDI branch: CONTROL 2 turns go to the randomizer"),
        Detour(0x4004ed6a, H("4ab946c7dd26"), "randseq", "rs_push_hook",
               "knob push 0x4004ecfc, a press: CONTROL 2 pushes go to the randomizer"),
        Detour(0x40050986, H("4e9026402f02"), "randseq", "rs_plock_hook",
               "p-lock editor, MIDI branch: no CC locks on CONTROL 2"),
    ),
    pokes=(
        Poke(E + 0x4e, expect=b"".join(_name(f"CC{n}") for n in range(5, 11)),
             write=b"".join(_name(s) for s in ("SCL", "UNDO", "RST", "RND", "PIT", "LEN+")),
             note="CONTROL 2 page-1 names"),
        Poke(E + 0x132, expect=H("40047bec"), write=H("400479b4"),
             note="CONTROL 2 widget, SCL: the plain knob, never the CC-off bar"),
        Poke(E + 0x13e, expect=H("40047bec") * 3, write=H("400479b4") * 3,
             note="CONTROL 2 widgets, RND / PIT / LEN+: the plain knob"),
    ),
    symbol_refs=tuple(SymbolRef(E + 0x102 + 4 * i, stock, "randseq", sym, note=f"CONTROL 2 slot {i} value text")
                      for i, (sym, stock) in enumerate(_FMT))
    + (SymbolRef(E + 0x136, 0x40047bec, "randseq", "rs_w_undo", note="CONTROL 2 widget, UNDO: the knob at the undo position"),
       SymbolRef(E + 0x13a, 0x40047bec, "randseq", "rs_w_rst", note="CONTROL 2 widget, RST: the Digitone's spring switch")),
)
