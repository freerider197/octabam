/* RANDOMIZE -- Jack's Digitone randomizer (rand-seq 5.2, freerider197/digitone-jack) on the Octatrack's MIDI tracks,
 * OS 1.40C. It lives on the MIDI CONTROL 2 page (FX2 key on a MIDI track), whose six knobs were CC5..CC10:
 *
 *   A SCL   scale for PIT: OFF, MAJ, MIN, DOR, LYD, MIX, HMI, PMA, PMI, BLU; push = scale off
 *   B UNDO  turn left = undo, turn right = redo, through the last 8 RND / PIT / LEN+ pushes of the track; push = undo.
 *           The knob points at where you are out of 8 (its own widget, so it follows every push).
 *   C RST   the Digitone's spring switch: a firm turn right throws it -- the track's randomizer starts over (RND, PIT,
 *           LEN+ to 0, note memory and undo gone) and every trig of the track goes -- and it springs back. The scale
 *           stays. Not undoable.
 *   D RND   0..100 % of the track length; push = clear the track's trigs and place that many at random. A new trig
 *           takes the note remembered for its step, so new trigs keep the notes PIT made.
 *   E PIT   0..24 semitones; push = every step (trig or not) gets a new note within +/-PIT of the NOTE page's NOTE.
 *           Leans upward, never below MIDI 24; with a scale, root / fifth / third come up more often and chords
 *           (NOT2..NOT4) move in scale steps.
 *   F LEN+  0..100 % of the trigs; push = exactly that share, at random, gets a LEN lock up to 4 steps longer than
 *           its original (never shorter, always from the original). At 0 % a push puts back every length LEN+ set.
 *
 * Where things live. The six knob values are the track's CC5..CC10 value bytes in the Part (so they are saved with
 * the project, per Part), stored scaled to 0..127 so the stock knob shows the position; the track's CTRL 2 enable
 * byte is kept at 0, so CC5..CC10 are never sent. Trigs and locks are the stock MIDI track record of the UI's
 * pattern (bank RAM and its CS1 copy, as the stock trig writer stores them). The note memory and the undo history
 * are RAM, per track, gone at power-off. The platform does not clear .bss on the unit: everything is set up by
 * init() on first use, behind a flag in .data. */

typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef unsigned long u32;

#define REG8(a)    (*(volatile u8 *)(a))
#define REG32(a)   (*(volatile u32 *)(a))

#define BANKP      REG32(0x46c82456UL)      /* the UI's bank blob */
#define UI_TRACK   REG8(0x100b14ccUL)       /* the UI's track (MIDI track 0..7 here) */
#define UI_PART    REG8(0x100b14cfUL)
#define UI_PAT     REG8(0x100b14d0UL)
#define TIMER      REG32(0xfc07c00cUL)      /* DTCN3: free-running, 132 MHz */
#define CS1_PATS   0x1001614eUL             /* battery-backed copy of the current bank's patterns */
#define CS1_PARTS  0x100a4eceUL             /* ... and of its Parts */
#define PARTS      0x8ed80UL
#define PART_STR   0x18b2UL
#define PAT_STR    0x8ed8UL
#define MREC       0x48d0UL                 /* MIDI track record in a pattern */
#define MREC_STR   0x8b0UL
#define MIDI_P1    0x3e2UL                  /* MIDI page-1 values in a Part, 0x20 per track */
#define LIVE_P1    0x46c76dc0UL             /* live copy, 0x44 per track */

#define REDRAW     ((void (*)(int))0x4004d948UL)
#define EDITED     ((void (*)(void))0x40027e00UL)
#define TRK_SYNC   ((void (*)(int))0x4009da20UL)
#define UI_E998    ((void (*)(int))0x4007e998UL)
#define LOCK_MAP   ((void (*)(void))0x400339d8UL)  /* per-step "has locks" maps the trig LEDs blink green from */
#define TRIG_LEDS  ((void (*)(void))0x40044920UL)  /* the trig keys' LEDs (GRID RECORDING) and the page's trig area */

/* record offsets */
#define M_TRIG     0x00                     /* 64-bit masks, byte 7 bit 0 = step 1 */
#define M_TLESS    0x08                     /* trigless trigs */
#define M_LONLY    0x10                     /* locks without a trig */
#define LK(s, f)   (0x30 + 32 * (s) + (f))  /* lock byte, 0xff = none */
#define TW(s)      (0x830 + 2 * (s))        /* trig word: count, micro timing, condition */
#define R_LEN      0x28                     /* per-track length */
/* page-1 flats */
#define F_NOTE     0
#define F_LEN      2
#define F_NOT2     3
#define F_SCL      24
#define F_UNDO     25
#define F_RST      26
#define F_RND      27
#define F_PIT      28
#define F_LENP     29
#define F_CTL2EN   0x1f

#define NTR        8
#define HIST       8
#define PIT_MAX    24                       /* PIT all the way up: +/-24 semitones (Jack, 29 Nov 2026; the Digitone has 36) */
#define PIT_FLOOR  24                       /* MIDI 24: octaves 0 and 1 are never generated */
#define PIT_TILT   60                       /* the top of the range is 1.6 times as likely as the bottom */
#define ROOT_PULL  7                        /* extra weight (% of the others) for the exact NOTE */
#define OCT_PULL   2                        /* ... and for each octave of it in range */
#define LEN_UP     24                       /* LEN+: at most 4 steps longer; LEN counts 1/6 step (6 = 1/16) */

#define C_SCL      4                        /* encoder counts per scale */
#define C_UNDO     3                        /* encoder counts per undo / redo (the Digitone's 12 at its finer knob) */
#define T_UNDO     19800000UL               /* 0.15 s between two undos from the knob */
#define C_RST      8                        /* one firm turn right throws the RST switch (12 felt too much, Jack 30 Nov) */
#define T_RST      66000000UL               /* 0.5 s without turning: a half-hearted RST turn fades */
#define T_SPRING   35640000UL               /* 0.27 s: the thrown switch springs back, as on the Digitone */
#define KNOB_TIMER(slot) REG32(0x46c7d248UL + 20UL * (slot))   /* stock's value-display countdown, 100 ms a unit */
#define KNOB_W     ((void (*)(int, int, int, int, int, void *, void *))0x400479b4UL)   /* the stock knob */
#define BLIT       ((void (*)(const void *, void *, int, int))0x400128a8UL)          /* (bitmap, surface, x, y) */

static const u16 scale_mask[10] = {0xFFF, 0xAB5, 0x5AD, 0x6AD, 0xAD5, 0x6B5, 0x9AD, 0x295, 0x4A9, 0x4E9};
static const char *const scale_short[10] = {"OFF", "MAJ", "MIN", "DOR", "LYD", "MIX", "HMI", "PMA", "PMI", "BLU"};

struct ent {                                /* one undo entry: what a push changed, as it was */
    u32 m[2];                               /* the steps it changed */
    u32 lkm[64];                            /* per step: which lock bytes it changed */
    u8 fm[64];                              /* per step: FM_* fields it changed */
    u8 kind;
    u8 bits[64];                            /* before the push ... */
    u8 lk[64][32];
    u8 tw[64][2];
    u8 nr[64], lo[64], ln[64], lf[64];
    u8 abits[64];                           /* ... and after it */
    u8 alk[64][32];
    u8 atw[64][2];
    u8 anr[64], alo[64], aln[64], alf[64];
};
struct trk {
    u32 pat;                                /* the pattern the history belongs to */
    u8 n, c;                                /* entries, cursor */
    u8 nr[64];                              /* note memory: the note made for each step + 1, 0 = none */
    u8 lo[64], ln[64], lf[64];              /* LEN+: original LEN lock, the one LEN+ wrote, whether LEN+ touched it */
    struct ent e[HIST];
};
static struct trk T[NTR];
static struct ent tmp;

u8 rs_ready __attribute__((section(".data"))) = 0;
static u32 rng __attribute__((section(".data"))) = 0x9E3779B9UL;
static int acc_scl __attribute__((section(".data"))) = 0;
static int acc_und __attribute__((section(".data"))) = 0;
static int acc_rst __attribute__((section(".data"))) = 0;
static u32 t_und __attribute__((section(".data"))) = 0;
static u32 t_rst __attribute__((section(".data"))) = 0;
static u32 t_thrown __attribute__((section(".data"))) = 0;
static u8 rst_on __attribute__((section(".data"))) = 0;

static void init(void)
{
    int t, s;
    if (rs_ready == 0x5a)
        return;
    for (t = 0; t < NTR; t++) {
        T[t].pat = 0xffffffffUL;
        T[t].n = 0;
        T[t].c = 0;
        for (s = 0; s < 64; s++) {
            T[t].nr[s] = 0; T[t].lo[s] = 0; T[t].ln[s] = 0; T[t].lf[s] = 0;
        }
    }
    rs_ready = 0x5a;
}

static u32 xorshift(void)
{
    rng ^= rng << 13;
    rng ^= rng >> 17;
    rng ^= rng << 5;
    return rng;
}

static void seed(void)
{
    rng ^= TIMER * 2654435761UL;
    if (!rng)
        rng = 0x9E3779B9UL;
}

/* ---- the pattern: bank RAM and its CS1 copy ---- */
static volatile u8 *bankp(void) { return (volatile u8 *)BANKP; }
static u32 roff(int t) { return (u32)UI_PAT * PAT_STR + MREC + (u32)t * MREC_STR; }
static u8 rd(int t, int o) { return bankp()[roff(t) + o]; }
static void wr(int t, int o, u8 v)
{
    bankp()[roff(t) + o] = v;
    ((volatile u8 *)CS1_PATS)[roff(t) + o] = v;
}
static int mbit(int t, int base, int s) { return (rd(t, base + 7 - (s >> 3)) >> (s & 7)) & 1; }
static void mset(int t, int base, int s, int on)
{
    int o = base + 7 - (s >> 3);
    u8 m = (u8)(1u << (s & 7)), v = rd(t, o), w = on ? (u8)(v | m) : (u8)(v & (u8)~m);
    if (w != v)
        wr(t, o, w);
}

static int tlen(int t)
{
    volatile u8 *p = bankp() + (u32)UI_PAT * PAT_STR;
    int l = p[0x8e55] ? rd(t, R_LEN) : p[0x8e53];
    if (l < 1) l = 1;
    if (l > 64) l = 64;
    return l;
}

/* ---- the Part: the track's MIDI page-1 bytes ---- */
static u32 poff(int t) { return (u32)UI_PART * PART_STR + MIDI_P1 + (u32)t * 0x20; }
static u8 pget(int t, int f) { return bankp()[PARTS + poff(t) + f]; }
static void pset(int t, int f, u8 v)
{
    bankp()[PARTS + poff(t) + f] = v;
    ((volatile u8 *)CS1_PARTS)[poff(t) + f] = v;
    if ((int)(s8)REG8(0x8000666eUL + t) == (int)REG8(0x80000002UL)
        && (int)(s8)REG8(0x80006676UL + t) == (int)REG8(0x80000003UL))
        REG8(LIVE_P1 + 0x44UL * t + f) = v;
}
static void ctrl_off(int t)                 /* CC5..CC10 are the randomizer now: never sent */
{
    if (pget(t, F_CTL2EN))
        pset(t, F_CTL2EN, 0);
}

/* the knob values, stored 0..127 so the stock knob shows where they are */
static int v_scl(int v) { v = (v + 7) / 14; return v > 9 ? 9 : v; }
static int v_pct(int v) { v = (2 * v + 2) / 5; return (v > 50 ? 50 : v) * 2; }   /* steps of 2 % */
static int v_pit(int v) { v = (4 * v + 10) / 21; return v > PIT_MAX ? PIT_MAX : v; }
static int g_scl(int t) { return v_scl(pget(t, F_SCL)); }
static int g_pct(int t, int f) { return v_pct(pget(t, f)); }
static int g_pit(int t) { return v_pit(pget(t, F_PIT)); }
static void s_scl(int t, int i) { pset(t, F_SCL, (u8)(i * 14)); }
static void s_pct(int t, int f, int p) { pset(t, f, (u8)(p / 2 * 5 / 2)); }
static void s_pit(int t, int p) { pset(t, F_PIT, (u8)((p * 21 + 2) / 4)); }
static int clampi(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }

static int root(int t)
{
    int r = pget(t, F_NOTE);
    return r > 127 ? 60 : r;
}

static void sync(int t)                     /* another pattern or bank: the history and the LEN+ memory belong to the old one */
{
    u32 id = BANKP + (u32)UI_PAT;
    int s;
    if (T[t].pat == id)
        return;
    T[t].pat = id;
    T[t].n = 0;
    T[t].c = 0;
    for (s = 0; s < 64; s++)
        T[t].lf[s] = 0;
}

static void refresh(int t)                  /* the stock knob handler's tail, as after any knob turn: without the LED
                                               pass a push left the trig LEDs as they were until the next turn */
{
    TRK_SYNC(t);
    TRK_SYNC(8 + t);
    REDRAW(-1);
    UI_E998(0);
    TRIG_LEDS();
}

static void edited(int t)                   /* as the stock trig and lock writers do */
{
    *(volatile u32 *)(BANKP + 0x9b332UL) = 1;
    REG32(0x100f8598UL) = 1;
    EDITED();
    LOCK_MAP();                             /* as the stock lock writers do: else the green (locked) trig LEDs go stale */
    TRK_SYNC(8 + t);
}

/* ---- scales (as on the Digitone) ---- */
static int in_scale(int q, int r, u16 mk) { return (mk >> (((q - r) % 12 + 12) % 12)) & 1; }

static int wgt(int q, int r, u16 mk)       /* gravity: root, fifth, third pull most */
{
    int deg = ((q - r) % 12 + 12) % 12;
    if (mk == 0xFFF) return 1;
    if (deg == 0) return 22;
    if (deg == 7) return 17;
    if (deg == 3 || deg == 4) return 15;
    return 8;
}

static int snap_note(int n, int r, u16 mk, int avoid)
{
    int d, c;
    for (d = 0; d < 12; d++) {
        c = n - d;
        if (c >= 0 && c <= 127 && c != avoid && in_scale(c, r, mk)) return c;
        c = n + d;
        if (d && c >= 0 && c <= 127 && c != avoid && in_scale(c, r, mk)) return c;
    }
    return n;
}

static int scale_degs(u16 mk, int *degs)
{
    int n = 0, d;
    for (d = 0; d < 12; d++)
        if ((mk >> d) & 1) degs[n++] = d;
    return n;
}

static int lat_idx(int note, int r, const int *degs, int nd)
{
    int rel = note - r, q = rel >= 0 ? rel / 12 : -((-rel + 11) / 12), pc = rel - 12 * q, p;
    for (p = 0; p < nd; p++)
        if (degs[p] == pc) break;
    return q * nd + p;
}

static int lat_note(int idx, int r, const int *degs, int nd)
{
    int q = idx >= 0 ? idx / nd : -((-idx + nd - 1) / nd), p = idx - q * nd;
    return r + 12 * q + degs[p];
}

/* A note or chord lock is written only where it differs from the track's own value (the Part's NOTE / NOT2..4):
 * on the OT a lock makes the trig blink green, so a lock that changes nothing looked like a locked trig (OCTAJACK24:
 * a second RND push wrote the remembered default note back as a lock). */
static void wlock(int t, int s, int f, int v)
{
    u8 w = v == pget(t, f) ? 0xff : (u8)v;
    if (rd(t, LK(s, f)) != w)
        wr(t, LK(s, f), w);
}

/* the chord of a trig (NOT2..NOT4: lock, else the Part; 64 = no note) */
static int step_note(int t, int s) { int v = rd(t, LK(s, F_NOTE)); return v > 127 ? pget(t, F_NOTE) : v; }
static int chord_offs(int t, int s, int *off)
{
    int k, v, n = 0;
    for (k = 0; k < 3; k++) {
        v = rd(t, LK(s, F_NOT2 + k));
        if (v > 127) v = pget(t, F_NOT2 + k);
        off[k] = v - 64;
        if (off[k]) n++;
    }
    return n;
}

/* the chord as scale-step distances from its root (snapped once to the scale) */
static int chord_shape(int n0, const int *off, int r, u16 mk, const int *degs, int nd, int *dk, int *used)
{
    int s0 = snap_note(n0, r, mk, -1), i0 = lat_idx(s0, r, degs, nd), k, nk, nu = 0;
    for (k = 0; k < 3; k++) {
        if (!off[k]) continue;
        nk = clampi(n0 + off[k], 0, 127);
        dk[nu] = lat_idx(snap_note(nk, r, mk, s0), r, degs, nd) - i0;
        used[nu++] = k;
    }
    return nu;
}

static void write_chord(int t, int s, int v, const int *dk, const int *used, int nu, int r, const int *degs, int nd)
{
    int k, o;
    for (k = 0; k < nu; k++) {
        o = lat_note(lat_idx(v, r, degs, nd) + dk[k], r, degs, nd) - v;
        if (o && o >= -64 && o <= 63)
            wlock(t, s, F_NOT2 + used[k], 64 + o);
    }
}

/* ---- undo timeline: a push stores the fields and lock bytes it changed, before and after. Undo puts a value back
 * only while it is still what the push wrote (redo the other way round), so whatever was edited since -- a trig or a
 * lock by hand, a pasted page, track or trig -- is left alone. ---- */
#define FM_TRIG 0x01
#define FM_TLESS 0x02
#define FM_LONLY 0x04
#define FM_TW 0x08
#define FM_NR 0x10
#define FM_LO 0x20
#define FM_LN 0x40
#define FM_LF 0x80
static void step_get(int t, int s, u8 *bits, u8 *lk, u8 *tw, u8 *mem)
{
    int f;
    *bits = (u8)(mbit(t, M_TRIG, s) | mbit(t, M_TLESS, s) << 1 | mbit(t, M_LONLY, s) << 2);
    for (f = 0; f < 32; f++) lk[f] = rd(t, LK(s, f));
    tw[0] = rd(t, TW(s));
    tw[1] = rd(t, TW(s) + 1);
    mem[0] = T[t].nr[s]; mem[1] = T[t].lo[s]; mem[2] = T[t].ln[s]; mem[3] = T[t].lf[s];
}

static void snap_take(int t)
{
    int s;
    u8 mem[4];
    for (s = 0; s < 64; s++) {
        step_get(t, s, &tmp.bits[s], tmp.lk[s], tmp.tw[s], mem);
        tmp.nr[s] = mem[0]; tmp.lo[s] = mem[1]; tmp.ln[s] = mem[2]; tmp.lf[s] = mem[3];
    }
}

static void ent_copy(struct ent *d, const struct ent *e)
{
    volatile u8 *vd = (volatile u8 *)d;
    const u8 *vs = (const u8 *)e;
    unsigned i;
    for (i = 0; i < sizeof(struct ent); i++) vd[i] = vs[i];
}

static void snap_push(int t, int kind)
{
    u8 bits, lk[32], tw[2], mem[4], fm;
    u32 m[2] = {0, 0}, lm;
    int s, f, i;
    struct trk *k = &T[t];
    for (s = 0; s < 64; s++) {
        step_get(t, s, &bits, lk, tw, mem);
        fm = (u8)((bits ^ tmp.bits[s]) & 7);
        if (tw[0] != tmp.tw[s][0] || tw[1] != tmp.tw[s][1]) fm |= FM_TW;
        if (mem[0] != tmp.nr[s]) fm |= FM_NR;
        if (mem[1] != tmp.lo[s]) fm |= FM_LO;
        if (mem[2] != tmp.ln[s]) fm |= FM_LN;
        if (mem[3] != tmp.lf[s]) fm |= FM_LF;
        lm = 0;
        for (f = 0; f < 32; f++)
            if (lk[f] != tmp.lk[s][f]) lm |= 1UL << f;
        tmp.fm[s] = fm;
        tmp.lkm[s] = lm;
        tmp.abits[s] = bits;
        for (f = 0; f < 32; f++) tmp.alk[s][f] = lk[f];
        tmp.atw[s][0] = tw[0]; tmp.atw[s][1] = tw[1];
        tmp.anr[s] = mem[0]; tmp.alo[s] = mem[1]; tmp.aln[s] = mem[2]; tmp.alf[s] = mem[3];
        if (fm || lm) m[s >> 5] |= 1UL << (s & 31);
    }
    if (!m[0] && !m[1])
        return;
    if (k->c < k->n)
        k->n = k->c;                        /* a new push drops whatever could still be redone */
    if (k->n >= HIST) {                     /* full: forget the oldest */
        for (i = 1; i < HIST; i++)
            ent_copy(&k->e[i - 1], &k->e[i]);
        k->n = HIST - 1;
    }
    tmp.m[0] = m[0];
    tmp.m[1] = m[1];
    tmp.kind = (u8)kind;
    ent_copy(&k->e[k->n], &tmp);
    k->n++;
    k->c = k->n;
}

static int tl_step(int t, int dir)          /* -1 undo, +1 redo; returns the kind, 0 = nothing to do */
{
    struct trk *k = &T[t];
    struct ent *e;
    u8 fm, fb, tb, *fl, *tl, *ft, *tt;
    u32 lm;
    int idx, s, f, b, u = dir < 0;
    static const int base[3] = {M_TRIG, M_TLESS, M_LONLY};
    if (u) { if (!k->c) return 0; idx = k->c - 1; }
    else   { if (k->c >= k->n) return 0; idx = k->c; }
    e = &k->e[idx];
    for (s = 0; s < 64; s++) {
        if (!(e->m[s >> 5] & (1UL << (s & 31))))
            continue;
        fm = e->fm[s];
        lm = e->lkm[s];
        fb = u ? e->abits[s] : e->bits[s];          /* from (what is there if nobody touched it) ... */
        tb = u ? e->bits[s] : e->abits[s];          /* ... to */
        for (b = 0; b < 3; b++)
            if ((fm & (1u << b)) && mbit(t, base[b], s) == ((fb >> b) & 1))
                mset(t, base[b], s, (tb >> b) & 1);
        fl = u ? e->alk[s] : e->lk[s];
        tl = u ? e->lk[s] : e->alk[s];
        for (f = 0; f < 32; f++)
            if ((lm & (1UL << f)) && rd(t, LK(s, f)) == fl[f])
                wr(t, LK(s, f), tl[f]);
        ft = u ? e->atw[s] : e->tw[s];
        tt = u ? e->tw[s] : e->atw[s];
        if ((fm & FM_TW) && rd(t, TW(s)) == ft[0] && rd(t, TW(s) + 1) == ft[1]) {
            wr(t, TW(s), tt[0]);
            wr(t, TW(s) + 1, tt[1]);
        }
        if (fm & FM_NR) T[t].nr[s] = u ? e->nr[s] : e->anr[s];
        if (fm & FM_LO) T[t].lo[s] = u ? e->lo[s] : e->alo[s];
        if (fm & FM_LN) T[t].ln[s] = u ? e->ln[s] : e->aln[s];
        if (fm & FM_LF) T[t].lf[s] = u ? e->lf[s] : e->alf[s];
    }
    k->c = (u8)(u ? idx : idx + 1);
    return e->kind;
}

/* ---- trigs ---- */
static void clear_locks(int t, int s)
{
    int f;
    for (f = 0; f < 32; f++)
        if (rd(t, LK(s, f)) != 0xff) wr(t, LK(s, f), 0xff);
}

static void remove_trig(int t, int s)       /* the step's locks go with it */
{
    mset(t, M_TRIG, s, 0);
    clear_locks(t, s);
}

static void place_trig(int t, int s)        /* a fresh trig, micro timing cleared as the stock trig key does */
{
    u16 w = (u16)(rd(t, TW(s)) << 8 | rd(t, TW(s) + 1));
    clear_locks(t, s);
    mset(t, M_LONLY, s, 0);
    mset(t, M_TRIG, s, 1);
    w &= 0xE07F;
    wr(t, TW(s), (u8)(w >> 8));
    wr(t, TW(s) + 1, (u8)w);
}

/* a new trig gets the note remembered for its step; with a scale its chord follows in scale steps */
static void apply_note(int t, int s, int target, int r, u16 mk, int sc, const int *degs, int nd)
{
    int off[3], dk[3], used[3], nu, k, nn, lo = 0, hi = 0;
    if (target < 0 || target > 127)
        return;
    chord_offs(t, s, off);
    if (sc && in_scale(target, r, mk)) {
        nu = chord_shape(pget(t, F_NOTE), off, r, mk, degs, nd, dk, used);
        for (k = 0; k < nu; k++) {
            nn = lat_note(lat_idx(target, r, degs, nd) + dk[k], r, degs, nd);
            if (nn < 0 || nn > 127) return;
        }
        wlock(t, s, F_NOTE, target);
        write_chord(t, s, target, dk, used, nu, r, degs, nd);
        return;
    }
    for (k = 0; k < 3; k++) {
        if (off[k] < lo) lo = off[k];
        if (off[k] > hi) hi = off[k];
    }
    if (target + lo < 0 || target + hi > 127)
        return;
    wlock(t, s, F_NOTE, target);
}

static void do_scatter(int t)
{
    int len = tlen(t), pct = g_pct(t, F_RND), n, i, j, s, r = root(t), sc = g_scl(t), nd, degs[12], m = 0;
    u8 idx[64];
    u16 mk;
    if (!pct)
        return;
    mk = scale_mask[sc];
    nd = scale_degs(mk, degs);
    seed();
    snap_take(t);
    for (s = 0; s < len; s++)
        if (mbit(t, M_TRIG, s)) {
            T[t].nr[s] = (u8)(step_note(t, s) + 1);   /* the trig's note is kept for its step */
            remove_trig(t, s);
        }
    for (s = 0; s < len; s++)
        if (!mbit(t, M_TLESS, s))           /* a trigless trig keeps its step */
            idx[m++] = (u8)s;
    n = (len * pct + 50) / 100;
    if (n > m) n = m;
    for (i = 0; i < n; i++) {
        j = i + (int)(xorshift() % (u32)(m - i));
        s = idx[j]; idx[j] = idx[i]; idx[i] = (u8)s;
        place_trig(t, s);
        if (T[t].nr[s])
            apply_note(t, s, T[t].nr[s] - 1, r, mk, sc, degs, nd);
    }
    snap_push(t, 1);
}

static long tilt_w(int q, int r, u16 mk, int vmin, int span)
{
    return (long)wgt(q, r, mk) * (100 + PIT_TILT * (q - vmin) / span);
}

static int chord_fits(int q, int r, const int *degs, int nd, const int *dk, int nu)
{
    int k, nn;
    for (k = 0; k < nu; k++) {
        nn = lat_note(lat_idx(q, r, degs, nd) + dk[k], r, degs, nd);
        if (nn < 0 || nn > 127) return 0;
    }
    return 1;
}

static void do_pitch(int t)
{
    int len = tlen(t), pr = g_pit(t), r = root(t), sc = g_scl(t), s, k, q, v, vmin, vmax, nd, has, lo, hi, span;
    int root_ok, oct_n, degs[12], off[3], dk[3], used[3], nu;
    long total, pick, w, wr_, wo;
    u16 mk;
    if (!pr)
        return;
    mk = scale_mask[sc];
    nd = scale_degs(mk, degs);
    seed();
    snap_take(t);
    for (s = 0; s < len; s++) {             /* every step gets a note, with a trig on it or not */
        has = mbit(t, M_TRIG, s);
        vmin = r - pr; if (vmin < 0) vmin = 0;
        vmax = r + pr; if (vmax > 127) vmax = 127;
        nu = 0; lo = 0; hi = 0;
        if (has) {
            chord_offs(t, s, off);
            if (sc)
                nu = chord_shape(step_note(t, s), off, r, mk, degs, nd, dk, used);
            else {
                for (k = 0; k < 3; k++) {
                    if (off[k] < lo) lo = off[k];
                    if (off[k] > hi) hi = off[k];
                }
                if (vmin < -lo) vmin = -lo;
                if (vmax > 127 - hi) vmax = 127 - hi;
            }
        }
        if (vmin < PIT_FLOOR) vmin = PIT_FLOOR;
        if (vmin > vmax) vmin = vmax;
        span = vmax - vmin; if (span < 1) span = 1;
        total = 0; root_ok = 0; oct_n = 0;
        for (q = vmin; q <= vmax; q++) {
            if (!in_scale(q, r, mk) || !chord_fits(q, r, degs, nd, dk, nu)) continue;
            total += tilt_w(q, r, mk, vmin, span);
            if (q == r) root_ok = 1;
            else if (q == r + 12 || q == r - 12) oct_n++;
        }
        wr_ = root_ok ? total * ROOT_PULL / 100 : 0;
        wo = total * OCT_PULL / 100;
        total += wr_ + wo * oct_n;
        if (total == 0) {
            v = r < vmin ? vmin : (r > vmax ? vmax : r);
        } else {
            pick = (long)(xorshift() % (u32)total);
            v = vmin;
            for (q = vmin; q <= vmax; q++) {
                if (!in_scale(q, r, mk) || !chord_fits(q, r, degs, nd, dk, nu)) continue;
                w = tilt_w(q, r, mk, vmin, span);
                if (q == r) w += wr_;
                else if (q == r + 12 || q == r - 12) w += wo;
                pick -= w;
                if (pick < 0) { v = q; break; }
            }
        }
        T[t].nr[s] = (u8)(v + 1);
        if (has) {
            wlock(t, s, F_NOTE, v);
            if (sc && total)
                write_chord(t, s, v, dk, used, nu, r, degs, nd);
        }
    }
    snap_push(t, 2);
}

static void do_lenplus(int t)
{
    int pct = g_pct(t, F_LENP), len, nt = 0, n, i, j, s, v, b, base, dflt;
    u8 idx[64], ext[64];
    struct trk *k = &T[t];
    snap_take(t);
    if (!pct) {                             /* 0 %: every length LEN+ changed goes back; a hand edit stays */
        for (s = 0; s < 64; s++)
            if (k->lf[s]) {
                if (rd(t, LK(s, F_LEN)) == k->ln[s] && k->lo[s] != k->ln[s])
                    wr(t, LK(s, F_LEN), k->lo[s]);
                k->lf[s] = 0;
            }
        snap_push(t, 3);
        return;
    }
    len = tlen(t);
    dflt = pget(t, F_LEN);
    seed();
    for (s = 0; s < 64; s++) ext[s] = 0;
    for (s = 0; s < len; s++)
        if (mbit(t, M_TRIG, s)) {
            if (!(k->lf[s] && rd(t, LK(s, F_LEN)) == k->ln[s])) {   /* not ours any more: what is there is the original */
                k->lo[s] = rd(t, LK(s, F_LEN));
                k->lf[s] = 1;
            }
            idx[nt++] = (u8)s;
        }
    n = (nt * pct + 50) / 100;
    for (i = 0; i < n; i++) {
        j = i + (int)(xorshift() % (u32)(nt - i));
        s = idx[j]; idx[j] = idx[i]; idx[i] = (u8)s;
        ext[s] = 1;
    }
    for (s = 0; s < len; s++)
        if (mbit(t, M_TRIG, s)) {
            base = k->lo[s];                /* always from the original: presses never pile up */
            v = base;
            if (ext[s]) {
                b = base == 0xff ? dflt : base;
                if (b <= 125) {             /* strictly longer, at most 4 steps; 126 is the longest, 127 INF */
                    v = b + 1 + (int)(xorshift() % LEN_UP);
                    if (v > 126) v = 126;
                }
            }
            if (rd(t, LK(s, F_LEN)) != (u8)v)
                wr(t, LK(s, F_LEN), (u8)v);
            k->ln[s] = (u8)v;
        }
    snap_push(t, 3);
}

static void do_reset(int t)
{
    int s;
    struct trk *k = &T[t];
    s_pct(t, F_RND, 0);                     /* the scale stays */
    s_pit(t, 0);
    s_pct(t, F_LENP, 0);
    for (s = 0; s < 64; s++) {
        k->nr[s] = 0; k->lo[s] = 0; k->ln[s] = 0; k->lf[s] = 0;
        if (mbit(t, M_TRIG, s))
            remove_trig(t, s);
    }
    k->n = 0;
    k->c = 0;
}

/* ---- the knob handler's MIDI CONTROL 2 branch: slot 0..5, encoder delta. 0 = stock's, 1 = handled (stock tail shows
 * the value), 2 = handled, no value display. ---- */
int rs_turn(int slot, int d)
{
    int t = UI_TRACK & 7, v, steps = 0;
    init();
    sync(t);
    ctrl_off(t);
    switch (slot) {
    case 0:
        acc_scl += d;
        while (acc_scl >= C_SCL) { acc_scl -= C_SCL; steps++; }
        while (acc_scl <= -C_SCL) { acc_scl += C_SCL; steps--; }
        if (steps) {
            v = clampi(g_scl(t) + steps, 0, 9);
            s_scl(t, v);
        }
        break;
    case 1:                                 /* UNDO, as on the Digitone: turn left = undo, right = redo */
        if ((d > 0 && acc_und < 0) || (d < 0 && acc_und > 0)) acc_und = 0;   /* a change of direction starts over */
        acc_und = clampi(acc_und + d, -2 * C_UNDO, 2 * C_UNDO);
        if (acc_und <= -C_UNDO || acc_und >= C_UNDO) {
            int dir = acc_und < 0 ? -1 : 1;
            if (TIMER - t_und >= T_UNDO) {
                acc_und -= dir * C_UNDO;
                t_und = TIMER;
                if (tl_step(t, dir))
                    edited(t);
                if (dir < 0 ? !T[t].c : T[t].c >= T[t].n) acc_und = 0;   /* nothing further that way */
            } else
                acc_und = dir * C_UNDO;
        }
        break;
    case 2:                                 /* RST, as on the Digitone: only a firm turn right throws it */
        if (TIMER - t_rst > T_RST) acc_rst = 0;
        t_rst = TIMER;
        if (d < -1) { acc_rst = 0; return 2; }   /* a left turn does nothing (one count back is knob jitter) */
        if (d > 0 && !(rst_on && TIMER - t_thrown < T_SPRING)) {
            acc_rst += d;
            if (acc_rst >= C_RST) {
                acc_rst = 0;
                do_reset(t);
                edited(t);
                rst_on = 1;
                t_thrown = TIMER;
                KNOB_TIMER(2) = 6;          /* the stock redraws when it runs out (~0.3 s): the switch springs back */
            }
        }
        return 2;
    case 3:
        s_pct(t, F_RND, clampi(g_pct(t, F_RND) + 2 * d, 0, 100));
        break;
    case 4:
        s_pit(t, clampi(g_pit(t) + d, 0, PIT_MAX));
        break;
    case 5:
        s_pct(t, F_LENP, clampi(g_pct(t, F_LENP) + 2 * d, 0, 100));
        break;
    default:
        return 0;
    }
    return 1;
}

/* ---- a knob push on MIDI CONTROL 2: slot 0..5, FUNC held. 1 = handled. ---- */
int rs_push(int slot, int func)
{
    int t = UI_TRACK & 7;
    if (slot < 0 || slot > 5)
        return 0;
    init();
    sync(t);
    ctrl_off(t);
    switch (slot) {
    case 0:
        if (!func) s_scl(t, 0);
        break;
    case 1:
        if (tl_step(t, -1)) edited(t);
        break;
    case 3:
        if (!func) { do_scatter(t); edited(t); }
        break;
    case 4:
        if (!func) { do_pitch(t); edited(t); }
        break;
    case 5:
        if (!func) { do_lenplus(t); edited(t); }
        break;
    }
    refresh(t);
    return 1;
}

/* ---- value text under the knobs: fmt(buf, value) as the stock formatters ---- */
static void put(char *b, const char *s) { while ((*b++ = *s++) != 0) ; }
static char *num(char *b, int v)
{
    char d[8];
    int n = 0;
    if (v < 0) { *b++ = '-'; v = -v; }
    do { d[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) *b++ = d[--n];
    *b = 0;
    return b;
}

void rs_f_scl(char *b, int v) { put(b, scale_short[v_scl(v & 0x7f)]); }
void rs_f_undo(char *b, int v)
{
    int t = UI_TRACK & 7;
    (void)v;
    init();
    if (!T[t].n) { put(b, "--"); return; }
    b = num(b, T[t].c);
    *b++ = '/';
    num(b, T[t].n);
}
void rs_f_rst(char *b, int v) { (void)v; put(b, "--"); }

/* ---- the UNDO knob and the RST switch: widgets in the descriptor's widget array (x, y, slot, value, flags, fmt, surface) ---- */
static int hist_live(int t) { return T[t].pat == BANKP + (u32)UI_PAT; }   /* another pattern: no history for it */

void rs_w_undo(int x, int y, int slot, int v, int flags, void *fmt, void *surf)
{
    int t = UI_TRACK & 7, c;
    (void)v;
    init();
    c = hist_live(t) ? T[t].c : 0;
    KNOB_W(x, y, slot, c * 16 > 127 ? 127 : c * 16, flags, fmt, surf);   /* where you are, out of 8, as on the Digitone */
}

/* the stock LFO.T-style toggle from the Digitone (17 x 9): OFF = small lever left, ON = filled; bitmap columns, bit 31 = bottom */
static const u32 sw_off_px[34] = {0x3E000000UL, 0x41000000UL, 0x9C800000UL, 0xBE800000UL, 0xBE800000UL, 0xBE800000UL, 0x9C800000UL, 0x80800000UL, 0x80800000UL, 0x80800000UL, 0x80800000UL, 0x80800000UL, 0x80800000UL, 0x80800000UL, 0x80800000UL, 0x41000000UL, 0x3E000000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL};
static const u32 sw_on_px[34] = {0x3E000000UL, 0x41000000UL, 0x9C800000UL, 0xBE800000UL, 0xBE800000UL, 0xBE800000UL, 0xBE800000UL, 0xBE800000UL, 0xBE800000UL, 0xA2800000UL, 0x9C800000UL, 0xBE800000UL, 0xBE800000UL, 0xBE800000UL, 0x9C800000UL, 0x41000000UL, 0x3E000000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL, 0xFF800000UL};
static const struct { u32 w, h, stride; const u32 *px, *mask; } sw_off = {17, 9, 1, sw_off_px, sw_off_px + 17},
    sw_on = {17, 9, 1, sw_on_px, sw_on_px + 17};   /* as stock's knob picture 0x400bd15a: columns, words per column, image, mask */

void rs_w_rst(int x, int y, int slot, int v, int flags, void *fmt, void *surf)
{
    (void)slot; (void)v; (void)flags; (void)fmt;
    if (rst_on && TIMER - t_thrown >= T_SPRING)
        rst_on = 0;
    BLIT(rst_on ? (const void *)&sw_on : (const void *)&sw_off, surf, x + 1, y + 6);   /* centred where the knob ring is */
}
void rs_f_pct(char *b, int v) { num(b, v_pct(v & 0x7f)); }
void rs_f_pit(char *b, int v) { num(b, v_pit(v & 0x7f)); }
