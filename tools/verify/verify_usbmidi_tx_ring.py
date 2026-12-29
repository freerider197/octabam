#!/usr/bin/env python3
"""USB MIDI transmit of a burst longer than one transfer, under the ColdFire port.

Reported on an MKI (#1016, xynta, 3 Nov 2026): the CC 61 dump is 283 CCs in
about 5 ms and 102 to 172 of them reached the host; `usbmidi_tx_drops` rose by
the rest. usbmidi.s queued a message into one 256-byte accumulator while a
transfer was in flight and dropped (and counted) what did not fit. The queue is
now that accumulator plus a ring of whole messages (RING_CAP bytes).

Cases, each through the firmware's own midi_send, with the host not reading
while the burst is sent:
  * 283 CCs: every message reaches EP2 IN, in order, and usbmidi_tx_drops
    does not move.
  * the ring full (head 0, tail 4093): the next message is dropped and counted.
  * a backlog at a cable pull: nothing queued for the old session reaches the
    new one (the ring is emptied at the session end and at SET_CONFIGURATION).
  * nobody reads the port for a second (usbmidi_tx_t moved back 1 s): what is
    queued is dropped, so is what follows; when the host reads again it gets
    the message that was in flight, All Notes Off on 16 channels, then live
    messages, and nothing old. Just under a second nothing is dropped.

SKIPs when the remix has no USB MIDI or the port is not built (`make emu-cf`).
"""
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import toolpath  # noqa: E402,F401
import usb_host  # noqa: E402  (tools/harness)
import verify_usbmidi_replug as rp  # noqa: E402  (KeepBench, drain, symbols, the senders' addresses)

from remix import registry  # noqa: E402

EMU = rp.EMU
IMAGE = rp.IMAGE
fails = rp.fails
check = rp.check


DTCN0 = 0xFC07000C      # DMA timer 0 count, 11.2896 MHz
STALE = 11289600        # usbmidi.s TX_STALE: 1 s of DTCN0
MINE = 0xBE     # channel 15: other modules' own CCs (CC FEEDBACK, ...) share EP2 IN in some remixes


def cc(i):
    """The i-th message: CC number i mod 128, value 1 + i div 128, on channel 15."""
    return bytes([MINE, i % 128, 1 + (i // 128) % 127])


def age(b, sym, counts):
    """The transfer in flight was sent `counts` of DTCN0 ago."""
    now = int.from_bytes(b.peek(DTCN0, 4), "big")
    b.poke(sym["usbmidi_tx_t"], ((now - counts) & 0xFFFFFFFF).to_bytes(4, "big"))


def burst(b, sym, n, first=0):
    """n messages in no time: a borrowed midi_send call takes about 10 ms of the
    port's time, so 283 of them would pass TX_STALE."""
    for i in range(first, first + n):
        age(b, sym, 0)
        rp.note(b, cc(i))


def drain512(b, seconds):
    """Every EP2 IN event packet until the device stops answering (reads of
    the endpoint's full 512 bytes: rp.drain reads 64 and cuts a coalesced
    transfer short)."""
    pk = []
    for line in b.stray:
        d = bytes.fromhex(line.split()[2]) if len(line.split()) > 2 else b""
        pk += [d[i:i + 4] for i in range(0, len(d) - 3, 4)]
    b.stray.clear()
    end = time.time() + seconds
    while time.time() < end:
        try:
            data = b.ep_in(2, 512, timeout=max(0.1, end - time.time()))
        except TimeoutError:
            break
        pk += [data[i:i + 4] for i in range(0, len(data) - 3, 4)]
    return pk


def received(b, seconds=3.0):
    """This gate's control-change events on EP2 IN, in arrival order. Other CCs the
    remix sends meanwhile (channel != 15) are not counted."""
    return [p[1:4] for p in drain512(b, seconds) if p[0] & 0x0F == 0x0B and p[1] == MINE]


def index_of(msg):
    return msg[1] + 128 * (msg[2] - 1)


def drops(b, sym):
    return int.from_bytes(b.peek(sym["usbmidi_tx_drops"], 4), "big")


def ring_cases(b, sym):
    n = 283
    d0 = drops(b, sym)
    burst(b, sym, n)
    got = received(b)
    idx = [index_of(m) for m in got]
    check(f"{n} CCs sent back to back: all {n} arrive on EP2 IN", len(got) == n, f"{len(got)} arrived")
    check(f"{n} CCs: in send order", idx == list(range(n)), idx[:6])
    check(f"{n} CCs: usbmidi_tx_drops does not move", drops(b, sym) == d0, f"{d0} -> {drops(b, sym)}")

    # the ring full: head 0, tail 4093 leaves 2 free bytes, a 3-byte message needs 4
    b.poke(sym["usbmidi_tx_rhead"], (0).to_bytes(2, "big"))
    b.poke(sym["usbmidi_tx_rtail"], (4093).to_bytes(2, "big"))
    d0 = drops(b, sym)
    rp.note(b, cc(0))
    dd = drops(b, sym) - d0
    b.poke(sym["usbmidi_tx_rtail"], (0).to_bytes(2, "big"))     # empty again before any kick can read the filler
    check("a message the ring has no room for is dropped and counted", dd == 1, f"drops +{dd}")

    # a backlog at the cable pull: nothing queued for the old session goes out in the next
    burst(b, sym, 150)      # 450 B: the stock midi_send path takes about 500 calls in a session without time passing
    b.stray.clear()
    b.unplug()
    b.plug()
    usb_host.enumerate_device(b, hs=True)
    stale = received(b, 2.0)
    check("backlog at a cable pull: no queued CC reaches the new session", not stale, f"{len(stale)} arrived")
    rp.transmits(b, "after the pull")


def unread_cases(b, sym):
    # nobody reads the port: the queue does not grow stale
    burst(b, sym, 150)
    d0 = drops(b, sym)
    age(b, sym, int(STALE * 0.9))
    rp.note(b, cc(150))
    check("unread for 0.9 s: nothing is dropped", drops(b, sym) == d0 and b.peek(sym["usbmidi_tx_stale"], 1) == b"\0")
    got = [index_of(m) for m in received(b)]
    check("... and all 151 messages arrive in order", got == list(range(151)), f"{len(got)} arrived")
    burst(b, sym, 150)
    d0 = drops(b, sym)
    age(b, sym, STALE)
    for i in range(150, 170):
        rp.note(b, cc(i))
    empty = all(b.peek(sym[s], 2) == b"\0\0" for s in ("usbmidi_tx_acc_len", "usbmidi_tx_rhead", "usbmidi_tx_rtail"))
    check("unread for 1 s: the queue is emptied and new messages are dropped and counted",
          empty and drops(b, sym) == d0 + 20, f"drops +{drops(b, sym) - d0}")
    pk = [p for p in drain512(b, 3.0) if p[0] & 0x0F == 0x0B and (p[1] == MINE or p[2] == 123)]
    off = [bytes([0x0B, 0xB0 + c, 123, 0]) for c in range(16)]
    # the drain above left a read pending: message 0 answered it, message 1 is the one that waited
    check("the host reads again: the message in flight, then All Notes Off on 16 channels, nothing old",
          [bytes(p) for p in pk] == [bytes([0x0B]) + cc(0), bytes([0x0B]) + cc(1)] + off, " ".join(bytes(p).hex() for p in pk))
    burst(b, sym, 5)
    got = [index_of(m) for m in received(b)]
    check("... and live messages follow", got == list(range(5)), got)


def run(cases):
    sym = rp.symbols()
    sock = f"/tmp/ot-txring-{os.getpid()}.sock"
    log = ROOT / "out/verify_usbmidi_tx_ring.log"
    with open(log, "w") as lf:
        emu = subprocess.Popen([str(EMU), "--image", str(IMAGE), "--usb-host", sock, "--usb-hold-ms", "300000"],
                               cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT)
    try:
        b = rp.KeepBench(sock, timeout=120.0)
        usb_host.enumerate_device(b, hs=True)

        cases(b, sym)
        b.sock.close()
    except Exception as e:  # noqa: BLE001 -- a hang is the finding
        check(f"the host script completed ({type(e).__name__}: {e})", False)
        emu.kill()
    try:
        emu.wait(timeout=120)
    except subprocess.TimeoutExpired:
        emu.kill()
        emu.wait()


def main():
    if not EMU.is_file():
        print("  [SKIP] verify_usbmidi_tx_ring: the port is not built (make emu-cf)")
        return 0
    if not IMAGE.is_file():
        print("  [FAIL] verify_usbmidi_tx_ring: no out/mainos_bus.bin (make bus)")
        return 1
    if "USB MIDI" not in registry.remix(os.environ.get("REMIX")).modules:
        print("  [SKIP] verify_usbmidi_tx_ring: the remix has no USB MIDI")
        return 0
    run(ring_cases)
    run(unread_cases)
    print(f"verify_usbmidi_tx_ring: {'OK' if not fails else f'{len(fails)} FAILED'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
