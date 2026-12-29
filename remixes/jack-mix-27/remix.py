"""jack-mix-27 -- lean: SYNTH MACHINE + SCALE QUANTIZER + TUNER (Tim v2.23) + USB MIDI (octabam v0.8) + USB AUDIO OUT (TRACKS MAIN CUE, 20 ch) + USB RESET FIX (octabam #1307) + MUTE_MODES (0.2.5c, fb02cf5) + RANDOMIZE (MIDI CONTROL 2), all 14 stock effects, on octabam 6e4aeb76 (Tim's octatrick pin)."""
from remix.schema import Pin, Proof, Remix
REMIX = Remix(
    name="jack-mix-27", family="mods", proof=Proof.PORT,
    proof_note="not yet run as one image",
    doc="SYNTH MACHINE + SCALE QUANTIZER + TUNER (Tim v2.23) + USB MIDI (octabam v0.8 fixes) + USB AUDIO OUT TRACKS MAIN CUE + USB RESET FIX + MUTE_MODES 0.2.5c + RANDOMIZE on MIDI CONTROL 2; all 14 stock effects.",
    modules=("SYNTH MACHINE", "SCALE QUANTIZER", "TUNER", "USB MIDI", "USB AUDIO OUT", "USB RESET FIX", "MUTE_MODES", "RANDOMIZE",
             "FILTER", "EQUALIZER", "PHASER", "COMPRESSOR", "DELAY", "PLATE REV", "SPRING REV", "DARK REV",
             "SPATIALIZER", "FLANGER", "CHORUS", "LO-FI", "DJ EQ", "COMB FILTER"),
    fallback="NONE",
    settings={("octabam.usb-audio-out", "LAYOUT"): Pin("TRACKS MAIN CUE")},
)
