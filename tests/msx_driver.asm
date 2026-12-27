; Runs the drawings in cases.bin (see run_msx.py); the emulator stops at case_done.
    INCLUDE "propfont.inc"
IFDEF STYLED                        ; the style is in the mode's high 5 bits
    INCLUDE "pf_style.inc"
ENDIF
    PUBLIC PF_WORK, case_done, all_done, measured
    defc PF_WORK = $C000
start:
    call $0072                      ; INIGRP
    di                              ; a pattern: a*37 + (a>>8)*11 + 5
    xor a
    out ($99),a
    ld a,$40
    out ($99),a
    ei
    ld hl,0
    ld c,5
fill:
    ld a,c
    out ($98),a
    add a,37
    ld c,a
    inc l
    jr nz,fill
    ld a,c                          ; 256*37 is 0 mod 256
    add a,11
    ld c,a
    inc h
    ld a,h
    cp 24
    jr nz,fill
    ld hl,PF_SCREEN
    call pf_init
    ld hl,($6000)
    call pf_set_font
    ld a,($6002)
    ld b,a
    ld hl,$6003
case:
    push bc
    ld a,(hl)
    inc hl
    push hl
IFDEF STYLED
    ld c,a
    rrca
    rrca
    rrca
    and 31
    call pf_set_style
    ld a,c
    and 7
ENDIF
    call pf_set_mode
    pop hl
    ld de,pf_clip_l
    ld bc,4
    ldir
    ld de,pf_clip_t
    ldi
    ldi
    push hl
    call pf_set_clip
    pop hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)
    inc hl
    push hl
IFDEF STYLED
    call pf_draw_styled
ELSE
    call pf_draw
ENDIF
    pop hl
    push hl
IFDEF STYLED
    call pf_styled_width
ELSE
    call pf_text_width
ENDIF
    ld (measured),hl
    pop hl
case_done:
    ld a,(hl)
    inc hl
    or a
    jr nz,case_done_skip
    pop bc
    djnz case
all_done:
    jr all_done
case_done_skip:
    ld a,(hl)
    inc hl
    or a
    jr nz,case_done_skip
    pop bc
    djnz case
    jr all_done
measured:
    defw 0
