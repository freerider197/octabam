#!/usr/bin/env python3
"""Make the empty test project the RANDOMIZE scenarios run on, with the firmware itself: boot the image on a blank
FAT card under the port and press YES six times (date dialog, CREATE NEW SET, name, open the set, CREATE EMPTY
PROJECT, name). The project files are the firmware's own output and stay in out/ (never in the repo).

    .venv/bin/python3 modules/rand-seq/tests/make_project.py     # -> out/rand-seq-tests/proj/ and rig.img
"""
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import toolpath  # noqa: E402,F401
import emu_card  # noqa: E402

OUT = ROOT / "out/rand-seq-tests"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tree = OUT / "blank_tree"
    shutil.rmtree(tree, ignore_errors=True)
    tree.mkdir()
    card = OUT / "blank.img"
    card.write_bytes(emu_card.build_image(str(tree), size_mb=64))
    script = OUT / "make_project.txt"
    t, lines = 0, []
    for gap in (2500, 1000, 1000, 2500, 2000, 1500):
        t += gap
        lines += [f"{t} key 0x31 down", f"{t + 100} key 0x31 up"]
    lines.append(f"{t + 14000} quit")
    script.write_text("\n".join(lines) + "\n")
    image = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out/mainos_bus.bin"
    r = subprocess.run([str(ROOT / "out/emu/ot_emu"), "--image", str(image), "--card", str(card), "--card-rw",
                        "--load-ms", "20000", "--live-script", str(script)], capture_output=True, text=True)
    if "ended on quit" not in r.stdout:
        sys.exit("make_project: the port did not finish the script:\n" + r.stdout[-1500:])
    files = emu_card.extract_image(card.read_bytes())
    proj = OUT / "proj"
    shutil.rmtree(proj, ignore_errors=True)
    proj.mkdir()
    n = 0
    for name, data in files.items():
        if name.startswith("Set 000000/PROJECT 000000/"):
            (proj / name.split("/")[-1]).write_bytes(data)
            n += 1
    if not (proj / "project.work").is_file() or not (proj / "bank01.work").is_file():
        sys.exit(f"make_project: no project on the card ({sorted(files)[:5]})")
    r = subprocess.run([sys.executable, str(ROOT / "tools/emu/ot_emu/stage_card.py"), str(proj), "OCTABAM", "RIG",
                        "--tree", str(OUT / "stage_tree"), "--out", str(OUT / "rig.img")], capture_output=True, text=True)
    if r.returncode:
        sys.exit("make_project: stage_card failed:\n" + r.stdout + r.stderr)
    print(f"{n} project files in {proj}; card {OUT / 'rig.img'} (OT_PROJECT={proj} for make check)")


if __name__ == "__main__":
    main()
