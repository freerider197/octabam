# Working in this repository

octabam is a remixer for the Octatrack's OS: it composes modules, each
credited to its author, into one image built from the user's own 1.40C.
`README.md` says what each module and remix is and where it has run;
`CHANGELOG.md` records each flashed image. `docs/README.md` lists every doc
by reader; `docs/contributing/PLACEMENT.md` is the architecture record for
where code goes and what is measured about the memory.

<!-- core rules v3: the same text in every project of the owner. The master is in freerider197/jackfresiasound-website: change it there first, raise the number, then copy it to every project in its docs/PROJECTS.md. Never change it in one project only: what differs goes in "This project" below, and that wins. -->
## Core rules (v3)

The owner is not a developer: short, plain answers; say what was verified and what was assumed.
**Don't ask, do.** A task is the go-ahead for all of it: issue, branch, commits, tests, push, PR. This is the owner's standing request and overrides a session's defaults ("no PR unless asked", a given branch name). Ask first only for the merge, for what can't be undone, and for what "This project" says.

**Right place?**
- `.claude/where.sh` runs when a session starts and compares it with "Runs in" below (it said nothing: run it yourself). WRONG PLACE: make that your first line to the owner, with what to pick instead, and do only what needs nothing from there.
- A site, tool or key is missing: don't guess and don't work around it. Name it and fix the environment itself (`get_environment`, then `update_environment` or `request_credential`), so the owner only approves the card.

**Start**
- One task = one issue = one session = one branch = one small PR. A new task is a new session (or `/clear`).
- No issue yet: create it first, with the goal and "done when" in 2–3 lines. Branch `claude/<issue#>-<short-topic>` from the project's base branch, made before the first commit.
- Read what the project already wrote down for this task (the issue, the map or brief, open items) before searching the code.
- Bigger job (a new feature, a refactor, many files): put a short summary of what you understood plus a rough token estimate in the issue, then do it. Don't wait for a go.
- A question gets an answer, not a build. A request that can be read two ways: take the likelier reading, say which in one line, and carry on.
- Only what was asked: no extra features, files, tests or doc rewrites. List ideas at the end.
- Work grows past the issue: create the follow-up issue yourself and finish this one.

**Don't pay twice**
- Find first (`grep -n`, small result), then read about 40 lines around it. History, data and generated files (CHANGELOG, HANDOFF, session notes, data, build output): grep only, never read whole.
- Don't re-read a file you already read this session unless it changed, and don't re-read a file after editing it to check the edit.
- Broad "where is X used?" searches go to a search subagent, so only its answer comes back.
- While working, run only the tests the change can reach; the full suite once, before the PR. Show only the end of a run (`| tail -5`).
- One best-guess version, not several variants.
- Setup that every session repeats (toolchains, packages, submodules) belongs in the environment's setup script: if you had to do it by hand, say so.

**Finish**
- Before "done": run the tests, report the count, and say what was not tested (e.g. "not tested on hardware").
- Commits: one change each, subject at most 72 characters, imperative. Never push to the default branch: open the PR ("Closes #N"), give the owner the link and ask "Shall I merge PR #N?". On the owner's yes, merge it yourself.
- **Version:** a change the owner can notice raises the version number, where "This project" says (last number: a fix, middle number: something new). No version number there: the PR number is the version. Tell the owner the number.
- One dated entry at the top of `CHANGELOG.md`, if the project keeps one.
- The owner corrects something every agent should know: propose one line for this project's `AGENTS.md`. If it belongs in every project, say "core rule" and change the master.

## This project (wins over the core rules)

**Runs in:** Mac (the project's folder there, no cloud environment)
- Base branch: `jack/jack-mix-26` of the owner's own fork, never the original project. Version: the number in the image's name.
- Issues are off (`CONTRIBUTING.md`), so the PR carries the goal and "done when", and branches are `claude/<short-topic>`; `CHANGELOG.md` records flashed images only.

The repo is organised as **modules** (`modules/<name>/manifest.py` declares one
contribution) composed into **remixes** (`remixes/<name>/remix.py` selects a
set, `README.md` beside it says where it has run; `remixes/test/<name>/`
carries one module for its gates).
`make modules` lists them, with the compatibility matrix; `make remix`
composes one. `docs/contributing/MODULES.md` is the contributor guide and
`CONTRIBUTING.md` the contract. The build refuses to start when two selected
modules claim the same FX2 id, cave, hook or detour span, poke, table or
symbol ref, runtime write, kept stock bytes, grown stock table,
core-private Y word, per-core FX2 buffer region or DSP data range
(`Claims.dsp_ranges`), or declare each other a conflict — by name.

**Modules come in kinds, and the traps below say which they belong to.** A
**ColdFire module** (linked GNU-as units, detours by symbol, a runtime in
DRAM: midisc, KITS, octalab, REPITCH) never touches the DSP and none of the DSP traps
apply to it; its own traps are in the last section. On the DSP side an
insert has no bus role, no shared-window claim, sits in both payloads and
runs on any track; a **server** pays for the rotation, the housekeeping
election, the auto-gain and the payload asymmetry, and most of the DSP
traps are a server's.

**A port is a proof.** The author's own build is the oracle: `pinned`,
`reference(addr)` and `Linked.reference` are three forms of one rule, and
the build refuses on drift. Never "port" by
rewriting; run their build against the shared stock image first.

**If you change the BUILD rather than a module, prove it changed nothing:**
`scripts/refhash.sh check` — 24 configurations, artifacts and build reports,
bit-identical against the baseline of your branch's merge-base with
origin/main (`tools/verify/refhash_store.py` saves it once per merge-base for
every worktree; `REFHASH_LOCAL=1` compares against a `save` of this tree). Every step
of the DRAM platform landed under that gate. (Since 10 Sep 2026 the report
prints tool paths; a path change is a report change and needs a re-save
after the artifacts are shown identical.)

**Never an Elektron byte in the repo** — no image, no slice, no `.syx`, in a
commit or on an issue. `.incbin` from the user's stock image at build time
is the pattern.

## Build and check

```bash
make modules                    # the index, the compatibility matrix, the remixes
make check REMIX=<name>         # build + cycles + every gate + boot under the port, no hardware
OT_PROJECT=<dir> [OT_BANK=2] make check REMIX=<name>   # + that project on the image under the port: ids, page-2 delivery, chain audio, main out
make bus REMIX=<name>           # THE build (XBUS=1 SPEC=1) -> out/mainos_bus.bin
make render REMIX=<name>        # hear the bus locally, ~6x real time
make reverb IN=loop.wav ARGS='--wet --mode all'
```

Never claim something works because it assembled or linked. `make check` is
the floor; `docs/contributing/TESTING.md` says what each gate proves and what
none of them can see.

**Before opening a PR, and again before merging one:** rebase onto
`origin/main`, then `make reach RUN=1 KEEP=1` on the rebased tree
(`CONTRIBUTING.md` "Before you open a PR" is the rule and the reason);
list each command and its result in the PR body. Passes whose image and
inputs did not move are reported `cached`.

**ALWAYS WORK IN A GIT WORKTREE, never in the main checkout.** Several
sessions share this repository at once; the main checkout's working tree,
index and stash list are theirs as much as yours. Start every task with
`git worktree add .claude/worktrees/<name> -b <branch> origin/main`, work
and run the gates there, and open the PR from it. Never `git stash` or
`git stash pop` in the main checkout: on 13 Sep 2026 a pop there took
another session's stash (`o14 port edits`) instead of the caller's own
and a `stash drop` removed it from the list -- restored by commit SHA,
but only because the dangling commits were still there. In a worktree:
`vendor/` and `.venv/` are symlinks to the main checkout's (gitignored,
and excluded in `.git/info/exclude`); `out/raw/section_3_MAIN_OS.bin`
must be there too (`make os && make recon`, or copy it); without them the
selftest reports "remix X does not build" and every gate fails before it
starts. `git submodule update --init` in the worktree as well. **Do NOT
symlink `out/emu`**: its CMake cache names the main checkout's sources,
so `cmake --build` there compiles THEIR `tools/emu/ot_emu`, not yours
(14 Sep 2026: a port edit "built" fine and the binary did not have it).
Build the port into the worktree: `make emu-cf` (a fresh cache, ~1 min).
`out/cache/` is the build's memo (the packed runtimes, keyed by the sha256
of their inputs; `tools/remix/pack.py`), per worktree and safe to
delete; `OCTABAM_NO_CACHE=1` builds cold when a build result is in doubt.
In a worktree `dsp_host` and `dsp_asm` are the main checkout's binaries; a branch
that changes `dsp_host.cpp` builds in an isolated tree, never into `vendor/`
→ `docs/TRAPS.md` "The same holds for `dsp_host`".

## Traps: read before you touch that area

`docs/TRAPS.md` holds the traps and the history word for word. Before you touch
an area, grep it for the quoted words below and read that paragraph. A new trap
goes there the moment it costs real work, with its line here.

**DSP side** (`docs/TRAPS.md` "Traps that have already cost real work")

- **assembler**: `tfr a,b`→`rnd b`, unknown `mpy` orders→`mpysu`, `cmp a,b`→`max a,b`; disassemble what you assemble → "The assembler mis-encodes instructions"
- **a0**: integer use of a0 is 2× the multiplier; pin it with a predictable-arithmetic test → "READING `a0` EXPOSES"
- **asr/Z**: `asr` leaves the remainder in a0 and Z tests all 56 bits; reload clean before a `teq`/`cmp` snap → "`asr #n,a,a` SHIFTS"
- **logical ops**: they leave A2/B2 stale and the next store saturates; use Tcc, not hand-rolled sign masks → "A logical op"
- **shared compare**: any arithmetic between Tcc's sharing one compare breaks them → "A Tcc pair that shares ONE compare"
- **move vs tfr**: `move a,b` limits, `tfr a,b` moves 56 bits; interchangeable only within 24 bits → "AN ACCUMULATOR-TO-ACCUMULATOR"
- **Tcc/clr operands**: `Tcc` takes a register source, `clr` an accumulator; move through `x0` → "`Tcc` takes a REGISTER source"
- **lua range**: d is −64..63 and wraps silently; past ±63 use `move r7,r5 / move #imm,n5 / move (r5)+n5` → "`lua (rN+d),rM`"
- **labels**: resolved by prefix; no new label may have an existing label as its prefix → "`dsp_asm` resolves labels by PREFIX"
- **markers in comments**: don't spell `$30000` or the `; X` markers in comments → "Build-time markers and base literals"
- **unrun forms**: a form the chip has never run is not proven by the port; grep stock payloads first → "AN INSTRUCTION FORM THE CHIP HAS NEVER RUN"
- **rep / DMA**: no `rep` in `init`/`proc`, no dense X work in a DMA's 8K block → "NO `rep` IN AN EFFECT'S"
- **SPEC/XBUS**: `SPEC=1` requires `XBUS=1`; do not ungate → "`SPEC=1` requires `XBUS=1`"
- **track mapping**: A = tracks 5-8 (BusVerb), B = 1-4 (BusDelay); test reverb on track 5 → "The track↔core mapping is INVERTED"
- **SEND knobs**: `DEL` and `REV` are `x:(r6+0)` and `x:(r6+1)` → "SEND's `DEL` and `REV`"
- **descriptor formatter**: it outranks the value count, and a clone inherits the donor's → "A DESCRIPTOR'S DISPLAY FORMATTER"
- **Unicorn EMAC**: stock Unicorn halves fractional multiplies; 2×/½-off arithmetic → suspect the instrument → "STOCK UNICORN HALVES"
- **Unicorn MAC-with-load**: three decode defects; the per-site shim stays → "STOCK UNICORN'S MAC-WITH-LOAD"
- **MACSR S/U**: bit 6, 16-bit rounding on read-out; read the CFPRM before touching `accRead` → "MACSR S/U IS BIT 6"
- **AGU modulo**: pre-decrement from a modulo base was mis-stepped (fixed in `agu.h`) → "THE VENDORED DSP AGU"
- **trampolines**: never rewrite emulated code in place → "A REWRITTEN TRAMPOLINE"
- **blind instruments**: before trusting a null result, ask what the instrument cannot see → "A MEASUREMENT CAN BE STRUCTURALLY BLIND"
- **bus clients**: a client that registers and writes zero dilutes everyone; gate registration on the knob → "A BUS CLIENT THAT REGISTERS"
- **r7 scratch**: `$00..$83` per instance, `$84+` hangs the unit; the slot census is the truth → "r7 scratch `$00..$83`"
- **dumps**: `SPEC=1` aliases the absent server to SEND; check what an entry points at → "A dump can resolve"
- **shared window**: payload A's half is fully owned; no delay lines below `0x38000` → "IN THE SHIPPING REMIX"
- **FX ids**: an FX2 id is also an FX1 id; key a slot on r7, never X:$213 → "AN FX2 ID IS ALSO AN FX1 ID"
- **dsp_host audio block**: it sits in stock scratch; `-audio 0` for a stock render → "`dsp_host`'S DEFAULT AUDIO BLOCK"
- **stock-table addresses**: right in A, 13 words off in B; declare them, audit both payloads → "AN ABSOLUTE STOCK-TABLE ADDRESS"
- **LFO knob words**: bits 8-15 are non-zero; mask with `and #>$7f0000` → "A KNOB WORD UNDER AN LFO"
- **descriptor names**: a name filling its field leaves no NUL → "A DESCRIPTOR NAME THAT EXACTLY FILLS"
- **old slot layouts**: a part saved under an older layout stalls the sequencer; `stamp-defaults` first → "A PART SAVED UNDER AN OLDER SLOT LAYOUT"
- **emulated load**: its part is not the part that plays; write fixtures into every part of every bank → "THE PART THE EMULATED LOAD APPLIES"
- **harness dispatcher**: the model is not the dispatcher; measure dispatcher facts under the port → "THE HARNESS'S MODEL OF THE DISPATCHER"
- **init and r1**: an effect's `init` must preserve r1 → "AN EFFECT'S `init` MUST PRESERVE r1"
- **knob vs publish**: a slot can draw a knob and publish nothing → "A parameter slot can draw a knob"
- **flash cycles**: expensive; render locally and measure first → "Flash cycles are expensive"
- **misbehaving unit**: `docs/contributing/FAILURE_MODES.md` first → "When the unit misbehaves"
- **persistent slots**: init must zero every slot the sample loop reads → "A PERSISTENT SLOT THAT INIT DOES NOT CLEAR"

**ColdFire / DRAM side** (`docs/TRAPS.md` "Traps on the ColdFire / DRAM side")

- **write-watch**: blind to a clear through the uncached alias → "A WRITE-WATCH ON CACHED ADDRESSES"
- **boot verifier**: a verifier that reads `out/` must know who wrote it last → "THE BOOT VERIFIER BOOTED THE WRONG IMAGE"
- **exit codes**: `make … | tail` reports tail's; `> log; echo $?` → "`make … | grep | tail`"
- **GNU as bytes**: `lea SYM:l`, `moveq`, the 2-mod-4 `-Ttext` → "Matching an author's bytes with GNU as"
- **loader registers**: only the port checks a boot stub's register discipline → "A loader draft clobbered d0"
- **fixed /tmp names**: parallel builds corrupt each other; mkdtemp per process → "TWO BUILDS ON ONE MACHINE"
- **replacing a stock routine**: can halt every other caller; diff callers with `tools/build/where.py` → "A MODULE THAT REPLACES A STOCK ROUTINE"
- **forked port**: shares DSP memory with siblings unless unshared → "A FORKED PORT SHARES ITS DSP MEMORY"
- **Rosetta**: `file out/emu/ot_emu` is the check → "THE PORT RAN UNDER ROSETTA"
- **report paths**: the report is API; re-save refhash only after the artifacts are shown identical → "The report is API"

**History** (`docs/TRAPS.md` "History")

- **removed files stay cited**: leave comments citing removed files alone; recover a file from git history → "Leave those citations alone"

## How claims are written here

The project has been burned by stale confident numbers more than once — a
cycle budget of 1080 that was never a ceiling, a burn probe that measured an
engine we do not ship, a blocker our own bisect had already falsified.

So: **separate measured from inferred.** `docs/firmware/CHIP.md` marks every number with
a confidence marker and keeps retracted values beside current ones. Do the
same. Say what would falsify a claim. Do not write "found it" for something
you have inferred, and when a retraction lands, propagate it to every document
that repeated the old number — not just the one you were editing.
