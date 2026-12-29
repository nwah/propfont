; The MSX2's SCREEN 8, for ../z88dk/propfont.asm: 256x212, a byte a pixel. A line is 256 bytes, so
; a strip is 8 bytes a row. The address on the VDP's port is 14 bits: register 14 has the rest,
; which changes every 64 lines. A cell of 8 lines never crosses that.
; PF_WORK has a page more, which turns 4 pixels into 4 bytes in the text's and background's color.
; Most modes needn't read the screen: they write only the pixels that change.
; DE' is the address on the screen while a strip is drawn directly.

    defc DATA  = $98
    defc CTRL  = $99
    defc DIRECT_FROM  = 0
    defc DIRECT_MODES = 5
    defc NIBBLES = PF_WORK/256+TABLE_PAGES+4

MACRO SET_ADDRESS                   ; DE = address, with bit 14 for writing. Destroys A
    ld a,e
    di
    out (CTRL),a
    ld a,d
    ei
    out (CTRL),a
ENDM

MACRO SCREEN_ENTER
    exx
    push hl
    push de
    push bc
    exx
ENDM
MACRO SCREEN_LEAVE
    xor a                           ; as the BIOS expects it
    call set_bank
    exx
    pop bc
    pop de
    pop hl
    exx
ENDM
MACRO CELL1
    exx
    call to_cell
    ld a,(color)
    ld b,a
    ld h,NIBBLES
    exx
ENDM
MACRO CELL2
    exx
    bit 7,d
    call nz,next_bank
    exx
ENDM
MACRO CELL3
    CELL2
ENDM
MACRO NEXT_COLUMN
ENDM
MACRO SKIP_COLUMN
ENDM

pf_set_screen:                      ; L = page, 0-1
    ld a,l
    add a,a
    add a,a
    ld (page0),a
    ret

place:
    ld c,a
    and $3F
    or $40
    ld (first),a
    ld a,c
    rlca
    rlca
    and 3
    ld hl,page0
    or (hl)
    ld (bank),a
    ld a,(mode)
    or a
    ld a,(ink)                      ; PF_OR
    jr z,pl_color
    ld a,(paper)                    ; PF_ERASE. The others don't use it
pl_color:
    ld (color),a
    ret

to_cell:                            ; DE = address of the column's first row, C = port
    ld a,(first)
    ld d,a
    ld a,(column+1)
    add a,a
    add a,a
    add a,a
    ld e,a
    ld c,DATA
    ld a,(bank)
    jr set_bank
next_bank:                          ; every 64 lines. Destroys A
    ld d,$40
    ld a,(bank)
    inc a
set_bank:                           ; A -> register 14
    ld (now),a
    di
    out (CTRL),a
    ld a,$80+14
    ei
    out (CTRL),a
    ret

; A row: A = 8 pixels. OUTI steps L, but never out of the table, and B down
MACRO SEND
    exx
    ld b,a
    SET_ADDRESS
    ld a,b
    and $F0
    rrca
    rrca
    ld l,a
    outi
    outi
    outi
    outi
    ld a,b
    add a,4
    add a,a
    add a,a
    and $3C
    ld l,a
    outi
    outi
    outi
    outi
    inc d
    exx
ENDM
copy:
    REPT 8
    ROW_BEGIN
    SEND
    ROW_END
    ENDR
copy_end:
    ret
invert:
    REPT 8
    ROW_BEGIN
    cpl
    SEND
    ROW_END
    ENDR
invert_end:
    ret
MACRO CHANGE_ROW draw
    ROW_BEGIN
    exx
    or a
    call nz,draw
    inc d
    exx
    ROW_END
ENDM
through:                            ; PF_OR and PF_ERASE
    REPT 8
    CHANGE_ROW runs
    ENDR
through_end:
    ret
flips:
    REPT 8
    CHANGE_ROW flip_row
    ENDR
flips_end:
    ret

; Write B where A has bits, from address DE on; C = port. The address is set at the start of
; each run of pixels. Destroys A and L.
; Going into pixel n: at pn the one before was not written, at qn it was.
runs:
    ld l,a
MACRO RUN pixel, p, q, next_p, next_q, after
p:
    sla l
    jr nc,next_p
    ld a,e
    add a,pixel
    di
    out (CTRL),a
    ld a,d
    ei
    out (CTRL),a
q:
    out (c),b
    sla l
    jr c,next_q
    ret z                           ; no more
    jr after
ENDM
    RUN 0, p0, q0, p1, q1, p2
    RUN 1, p1, q1, p2, q2, p3
    RUN 2, p2, q2, p3, q3, p4
    RUN 3, p3, q3, p4, q4, p5
    RUN 4, p4, q4, p5, q5, p6
    RUN 5, p5, q5, p6, q6, p7
    RUN 6, p6, q6, p7, q7, p8
    RUN 7, p7, q7, p8, p8, p8
p8:
    ret

; Swap the text's and the background's color where A has bits, from address DE on.
; Destroys A, B, HL.
flip_row:
    ld b,a
    ld a,e
    di
    out (CTRL),a
    ld a,d
    and $3F
    ei
    out (CTRL),a
    ld hl,old
    REPT 8
    in a,(DATA)
    ld (hl),a
    inc hl
    ENDR
    ld a,e                          ; reading up to the end of a bank steps register 14
    cp $F8
    ld a,(now)
    call z,set_bank
    SET_ADDRESS
    push de
    ld de,(flip)
    ld hl,old
    REPT 8
    sla b
    sbc a,a
    and e
    xor (hl)
    inc hl
    out (DATA),a
    ENDR
    pop de
    ret

strips:
    defb (through_end-through)/8
    defw through
    defb (copy_end-copy)/8
    defw copy
    defb (invert_end-invert)/8
    defw invert
    defb (flips_end-flips)/8
    defw flips
    defb (through_end-through)/8
    defw through

; For the edges. Each row has the pixels to change, and what they change to:
;   change = (row | R) & mask, color = (row & P) ^ Q
; The core calls read_strip to combine outb[] with 1-bit pixels itself, but here it does it all,
; and returns to where masked would.
read_strip:                         ; C = mask
    pop hl
    pop hl
    ld a,(mode)
    jr blend
write_strip:                        ; whole bytes, already inverted if need be
    ld c,$FF
    ld a,PF_COPY
blend:
    ld b,a
    add a,a
    add a,b
    ld hl,rules
    call index
    ld (rule_p+1),a
    inc hl
    ld a,(hl)
    ld (rule_q+1),a
    inc hl
    ld a,(hl)
    ld (rule_r+1),a
    ld a,c
    ld (rule_m+1),a
    ld a,b
    cp PF_XOR
    ld hl,bl_set
    jr nz,bl_kind
    ld hl,bl_flip
bl_kind:
    ld (bl_jump+1),hl
    call to_cell
    ld a,(rows)
    ld b,a
    ld hl,OUTB
bl_row:
    push bc
    push hl
    ld b,(hl)
    ld a,b
rule_r:
    or 0
rule_m:
    and 0
    jr z,bl_next
bl_jump:
    jp 0
bl_flip:
    call flip_row
    jr bl_next
bl_set:
    ld h,a                          ; the pixels to change
    ld a,b
rule_p:
    and 0
rule_q:
    xor 0
    and h
    push af
    xor h                           ; those that become the background's color
    ld hl,(paper)
    ld b,l
    call nz,runs
    ld a,e                          ; writing the last pixel of a bank steps register 14 too
    cp $F8
    ld a,(now)
    call z,set_bank
    pop af
    ld hl,(ink)
    ld b,l
    call nz,runs
bl_next:
    pop hl
    pop bc
    inc l
    inc d
    bit 7,d
    call nz,next_bank
    djnz bl_row
    ret

rules:                              ; P, Q, R
    defb $00,$FF,$00                ; OR: the text's color, where there is text
    defb $FF,$00,$FF                ; COPY
    defb $FF,$FF,$FF                ; INVERT
    defb $00,$00,$00                ; XOR: only R counts
    defb $00,$00,$00                ; ERASE: the background's color, where there is text

set_up:                             ; for pf_init
    ld de,$FF03
    ; fall into pf_set_colors

; D = text's color, E = background's. pf_init makes them white on blue. Destroys AF, BC, DE, HL.
; PF_XOR swaps these two colors, and others as it goes.
pf_set_colors:
    ld a,e
    ld (paper),a
    ld a,d
    ld (ink),a
    xor e
    ld (flip),a
    ld hl,NIBBLES*256
    ld c,l
sc_nibble:
    ld a,c
    rlca
    rlca
    rlca
    rlca
    ld b,4
sc_pixel:
    ld (hl),e
    rlca
    jr nc,sc_same
    ld (hl),d
sc_same:
    inc l
    djnz sc_pixel
    inc c
    bit 4,c
    jr z,sc_nibble
    ret

first:  defb 0                      ; the high byte of the first line's address
bank:   defb 0                      ; and register 14 for it
page0:  defb 0
now:    defb 0                      ; what register 14 is
ink:    defb 0
paper:  defb 0
flip:   defb 0
color:  defb 0                      ; what PF_OR or PF_ERASE draws in
old:    defs 8
