"""USB MIDI -- the firmware's dormant USB-MIDI half, completed.

OS 1.40C ships a USB-MIDI transmit encoder and the EP2 primitives that
nothing reaches, and no receive decoder. markandrus (octemu, MIT) wired it
in: grown configuration descriptors (MSC + AudioControl + MIDIStreaming,
EP2 bulk both ways), EP2 brought up at SET_CONFIGURATION, EP2 completions
dispatched from the USB ISR into a new receive decoder that feeds the same
byte path DIN MIDI uses, and both transmit senders (channel messages and
the realtime bytes) mirrored into the dormant encoder. The port sits on
the DRAM platform instead of his in-image free zone; README.md has what
differs and what was measured.
"""
import importlib.util
import pathlib

from remix import schema
from remix.schema import Category, Proof, Detour, Gate, Kind, Linked, Module, SymbolRef

# Manifests are executed from source, not imported as a package; the
# descriptor generator beside this file is loaded by path.
_spec = importlib.util.spec_from_file_location(
    "usbmidi_descriptors", pathlib.Path(schema.__file__).resolve().parents[2] / "modules/usb-midi/descriptors.py")
descriptors = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(descriptors)

H = bytes.fromhex

MODULE = Module(
    name="usb-midi", key="USB MIDI", kind=Kind.CF_PATCH,
    category=Category.MIDI_USB, author="markandrus/octemu", author_url="https://github.com/markandrus/octemu",
    proof=Proof.HARDWARE, proof_note="Sam's MKII (image 64, 25 Sep 2026: enumerates, receives 7,950 msg/s); Tim's MKI (OCTATRICK9, 26 Sep 2026); USB clock tempo on Kazeko's MKI (#633, 6 Oct 2026); transmit, and transmit after three cable replugs, on Ignorato's MKII (OCTABAM21, 9 Oct 2026, macOS and Windows 10)",
    doc="Class-compliant USB-MIDI in and out on the OT's own USB port, mirroring the DIN ports (markandrus/octemu).",
    linked=(
        # octabam v0.8's modules/usb/usbmidi.s, verbatim (markandrus/octemu's
        # usb-midi.s at 6a9ff68, MIT, is its starting text): the send queue and
        # the receive path are one unit since octabam's 4 Nov 2026
        Linked("usbmidi", "modules/usb-midi/usbmidi.s", cpu="54455", dram=True),
        Linked("usbmidi_clamp", "modules/usb-midi/clamp.s", cpu="54455", dram=True),
        # the four configurations for THIS remix (124 B, or 250 B with USB
        # AUDIO's function added) and the absolute `cfg_len` the clamps read
        Linked("usbmidi_cfg", "modules/usb-midi/cfg.s", cpu="5475", dram=True,
               include=descriptors.remix_inc),
    ),
    gates=(Gate("tools/verify/verify_usbmidi_rx.py", stage="image"),
           Gate("tools/verify/verify_usbmidi_clock.py", stage="image"),
           Gate("tools/verify/verify_usbmidi_replug.py", stage="image"),
           Gate("tools/verify/verify_usbmidi_tx_ring.py", stage="image"),
           Gate("tools/verify/verify_usbmidi_isr.py", venv=True, stage="image"),
           Gate("tools/verify/verify_usb_midi_disk.py", stage="image"),
           Gate("tools/verify/verify_usb_midi_din_mix.py", stage="image")),
    detours=(
        Detour(0x4001d9ca, H("4879400b9868"), "usbmidi", "usbmidi_rx_setcfg_shim",
               "SET_CONFIGURATION body: note the speed, then usbmidi's EP2 bring-up (512-byte packets at high speed)"),
        Detour(0x4001e606, H("2039fc0b01ac"), "usbmidi", "usbmidi_rx_isr_shim",
               "usb_isr UI path: EP2 OUT completions -> decode with FIFO room / re-prime, then usbmidi's EP2 IN kick"),
        Detour(0x40010bc8, H("4fefffec48d7043c"), "usbmidi", "usbmidi_send_shim",
               "midi_send entry: queue the message for the USB encoder", pad_to=8),
        Detour(0x400108b0, H("2f02122f000b"), "usbmidi", "usbmidi_prio_shim",
               "priority (realtime) byte sender: queue the byte for the USB encoder"),
        # Bus reset and session end take EP2 down (usbmidi.s); the same two
        # sites as USB AUDIO's audio_reset_shim / audio_sessend_shim, which
        # override these and call usbmidi_rx_bus_end when a USB AUDIO module
        # is in the remix.
        Detour(0x4001e91c, H("4ebaed9a7040"), "usbmidi", "usbmidi_rx_reset_shim",
               "USBSTS.URI handler: a bus reset takes EP2 down until the next SET_CONFIGURATION"),
        Detour(0x4001e952, H("2039fc0b0140"), "usbmidi", "usbmidi_rx_sessend_shim",
               "OTGSC.BSVIS session end (cable pulled): the same, before USBCMD.RS is cleared"),
        Detour(0x4001daec, H("303946c8ce0c"), "usbmidi", "usbmidi_clrfeat_shim",
               "CLEAR_FEATURE(ENDPOINT_HALT): answer for EP2 instead of stalling"),
        Detour(0x4001eb44, H("202f000423c0460bb422"), "usbmidi", "usbmidi_medium_shim",
               "the MSC medium setter (DISK MODE on and off): pause USB MIDI while the host has the card (octabam #1256)",
               pad_to=10),
        # GET_DESCRIPTOR(CONFIG / OTHER_SPEED): the responder's two hardcoded
        # clamps (moveq #32,d0 / cmpl d2,d0 / bcs +4) become min(wLength, cfg_len)
        Detour(0x4001d858, H("7020b0826504"), "usbmidi_clamp", "usbmidi_clamp1_shim",
               "config responder: clamp the reply to the grown configuration's length"),
        Detour(0x4001d896, H("7020b0826504"), "usbmidi_clamp", "usbmidi_clamp2_shim",
               "other-speed responder: the same clamp"),
    ),
    # GET_DESCRIPTOR(CONFIG): the responder's four `pea <table>` operands.
    symbol_refs=(
        SymbolRef(0x4001d882, 0x400e201c, "usbmidi_cfg", "cfg_fs", "full-speed configuration"),
        SymbolRef(0x4001d88a, 0x400e203c, "usbmidi_cfg", "cfg_hs", "high-speed configuration"),
        SymbolRef(0x4001d8c0, 0x400e207c, "usbmidi_cfg", "cfg_os_hs", "other-speed (type 7), 512-byte EPs"),
        SymbolRef(0x4001d8c8, 0x400e205c, "usbmidi_cfg", "cfg_os_fs", "other-speed (type 7), 64-byte EPs"),
        SymbolRef(0x400d2db8, 0x40005a48, "usbmidi", "usbmidi_clk_tick",
                  "realtime table, 0xF8: the tick's own interval, then stock's clock handler (octabam #1565)"),
    ),
)
