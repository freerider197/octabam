# jack-mix-27

jack-mix-26 with USB MIDI from octabam v0.8, USB RESET FIX and MUTE_MODES 0.2.5c. Nothing else changes.

- USB: files copied off the card in USB DISK MODE no longer get damaged while CLOCK SEND is on; long MIDI bursts go out whole; MIDI in no longer loses or repeats messages; a late clock tick from the computer no longer makes the tempo jump; with clock on both DIN and USB, DIN wins. USB MIDI is silent while USB DISK MODE is on. A program that opens the USB port late no longer gets a burst of old MIDI (this fork's addition).
- USB reset: a computer waking from sleep no longer freezes the unit (a stock fault, two bytes, by xynta).
- Mute modes: in OTFX-T and DT-T a muted track's trigs leave the ringing sound alone, THRU and PICKUP go quiet, NEIGHBOR chains mute as on stock, and the first trig after an unmute has its own locks.
