| Generated randseq.s appends these three detour stubs to the C code.
| CTL2 is the MIDI CONTROL 2 page descriptor (P), 0x400d4486.
        .text
        .balign 4
        .global rs_knob_hook, rs_push_hook, rs_plock_hook

| Knob handler 0x40055008, its MIDI branch (0x40055304): d5 = slot, a4 = delta,
| a3 = the page descriptor. On CONTROL 2 the randomizer takes the turn; the
| stock tail 0x40055430 shows the value, marks the Part edited and redraws
| (rs_turn 2: from 0x40055448, without the value display).
rs_knob_hook:
        move.l  %a3,%d0
        cmp.l   #0x400d4486,%d0
        bne.s   1f
        move.l  %a4,-(%sp)
        move.l  %d5,-(%sp)
        jsr     rs_turn
        addq.l  #8,%sp
        tst.l   %d0
        beq.s   1f
        moveq   #2,%d1
        cmp.l   %d1,%d0
        beq.s   2f
        jmp     0x40055430              | 1: stock tail with the value display
2:      jmp     0x40055448              | 2: stock tail without it (RST sets its own)
1:      mvz.b   0x100b14cf,%d3          | displaced
        jmp     0x4005530a

| Knob push 0x4004ecfc, a press (0x4004ed6a): d3 = slot (key - 0x38).
| On a MIDI track's CONTROL 2 page the randomizer takes it (FUNC + push too,
| which stock uses to switch a CC on or off).
rs_push_hook:
        tst.l   0x80000012              | MIDI mode
        beq.s   1f
        moveq   #5,%d0
        cmp.l   %d3,%d0
        bcs.s   1f                      | slot 0..5 only (the LEVEL push is 6)
        move.l  #-1,-(%sp)
        move.l  #-1,-(%sp)
        jsr     0x40031ee0              | the page descriptor
        addq.l  #8,%sp
        cmp.l   #0x400d4486,%d0
        bne.s   1f
        move.l  0x46c7dd26,-(%sp)       | FUNC held
        move.l  %d3,-(%sp)
        jsr     rs_push
        addq.l  #8,%sp
        tst.l   %d0
        beq.s   1f
        jmp     0x4004ef28              | stock's tail after a push
1:      tst.l   0x46c7dd26              | displaced
        jmp     0x4004ed70

| P-lock editor 0x400508e4, MIDI branch (0x40050986): with a trig held, a
| CONTROL 2 knob records no lock (the randomizer's knobs are not CCs).
rs_plock_hook:
        jsr     (%a0)                   | displaced: a0 = 0x40031f28, the page descriptor
        movea.l %d0,%a3                 | displaced
        cmp.l   #0x400d4486,%d0
        beq.s   1f
        move.l  %d2,-(%sp)              | displaced
        jmp     0x4005098c
1:      jmp     0x40050f16              | the editor's own exit
