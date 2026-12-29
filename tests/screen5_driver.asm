; Runs the drawings in cases.bin (see run_screen5.py); the emulator stops at case_done.
    INCLUDE "propfont.inc"
    EXTERN pf_set_colors
    PUBLIC PF_WORK, PF_COLORS, case_done, all_done, results
    defc PF_WORK = $C000
    defc PF_COLORS = $E800
start:
    ld a,5
    call $005F                      ; CHGMOD
; All of pages 0 and 1: address HL has pixels n and n+1, n = l*2 + h*5 + (l>>7)*3
    ld e,0                          ; register 14
fill_bank:
    di
    ld a,e
    out ($99),a
    ld a,$80+14
    out ($99),a
    xor a
    out ($99),a
    ld a,$40
    out ($99),a
    ei
    ld a,e                          ; H = the address's high byte
    rrca
    rrca
    ld h,a
    ld l,0
fill:
    ld a,h
    add a,a
    add a,a
    add a,h
    add a,l
    add a,l
    bit 7,l
    jr z,fill_even
    add a,3
fill_even:
    ld c,a
    inc a
    and $0F
    ld b,a
    ld a,c
    rlca
    rlca
    rlca
    rlca
    and $F0
    or b
    out ($98),a
    inc hl
    ld a,h
    and $3F
    or l
    jr nz,fill
    inc e
    ld a,e
    cp 4
    jr nz,fill_bank
    di
    xor a
    out ($99),a
    ld a,$80+14
    out ($99),a
    ei
    ld a,($6003)                    ; the page
    ld l,a
    ld h,0
    call pf_init
    ld hl,($6000)
    call pf_set_font
    ld a,($6002)
    ld b,a
    ld hl,$6004
case:
    push bc
    ld b,(hl)                       ; mode
    inc hl
    ld a,(hl)                       ; colors
    inc hl
    push hl
    push bc
    call pf_set_colors
    pop bc
    ld a,b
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
    exx                             ; what pf_draw must leave alone
    ld bc,$1234
    ld de,$5678
    ld hl,$9ABC
    exx
    ld ix,$DEF0
    ld iy,$2468
    call pf_draw
    exx
    ld (results+2),bc
    ld (results+4),de
    ld (results+6),hl
    exx
    ld (results+8),ix
    ld (results+10),iy
    pop hl
    push hl
    call pf_text_width
    ld (results),hl
    pop hl
case_done:
    ld a,(hl)                       ; past the text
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
results:                            ; width, BC', DE', HL', IX, IY
    defs 12
