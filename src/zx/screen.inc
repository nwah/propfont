; The ZX Spectrum's screen, for ../z88dk/propfont.asm. It is ordinary memory, so
; every mode is drawn directly. An address is
;   high byte 010 TT LLL, low byte RRR CCCCC
; third, line of the cell, row of cells, column: down a cell is INC H, and to the
; next cell is 32 more in the low byte, with a new high byte.
; HL' is the address on the screen while a string is drawn.

    defc DIRECT_FROM  = 0
    defc DIRECT_MODES = 5

MACRO SCREEN_ENTER
    exx
    push hl                         ; BASIC needs it
    exx
ENDM
MACRO SCREEN_LEAVE
    exx
    pop hl
    exx
ENDM
MACRO CELL1
    exx
first:
    ld hl,0                         ; column 0 of the first line
    ld a,(column+1)
    add a,l
    ld l,a
    exx
ENDM
MACRO CELL2
    exx
    ld a,l
    add a,32
    ld l,a
high2:
    ld h,0
    exx
ENDM
MACRO CELL3
    exx
    ld a,l
    add a,32
    ld l,a
high3:
    ld h,0
    exx
ENDM
MACRO NEXT_COLUMN                   ; CELL1 works it out
ENDM
MACRO SKIP_COLUMN
ENDM

pf_set_screen:
    ld a,h
    ld (page0),a
    ret

place:
    ld c,a
    add a,a
    add a,a
    and $E0
    ld (first+1),a
    ld hl,page0
    ld a,c
    and 7
    ld b,a
    ld a,c
    call third
    or b
    ld (first+2),a
    ld a,c
    add a,8
    call third
    ld (high2+1),a
    ld a,c
    add a,16
    call third
    ld (high3+1),a
    ret

third:                              ; A = line -> A = high byte of its cell. HL = page0
    rrca
    rrca
    rrca
    and $18
    or (hl)
    ret

strip_top:                          ; HL = the strip's first byte on the screen, B = rows
    ld hl,(first+1)
    ld a,(column+1)
    add a,l
    ld l,a
    ld a,(rows)
    ld b,a
    ret

read_strip:
    call strip_top
    ld de,BG
rd_row:
    ld a,(hl)
    ld (de),a
    inc e
    inc h                           ; down a line
    ld a,h
    and 7
    jr nz,rd_same
    ld a,l                          ; in the next cell
    add a,32
    ld l,a
    jr c,rd_same                    ; in the next third
    ld a,h
    sub 8
    ld h,a
rd_same:
    djnz rd_row
    ret

write_strip:
    call strip_top
    ld de,OUTB
wr_row:
    ld a,(de)
    ld (hl),a
    inc e
    inc h
    ld a,h
    and 7
    jr nz,wr_same
    ld a,l
    add a,32
    ld l,a
    jr c,wr_same
    ld a,h
    sub 8
    ld h,a
wr_same:
    djnz wr_row
    ret

copy:
    REPT 8
    ROW_BEGIN
    exx
    ld (hl),a
    inc h
    exx
    ROW_END
    ENDR
copy_end:
    ret
invert:
    REPT 8
    ROW_BEGIN
    cpl
    exx
    ld (hl),a
    inc h
    exx
    ROW_END
    ENDR
invert_end:
    ret
draw_or:
    REPT 8
    ROW_BEGIN
    exx
    or (hl)
    ld (hl),a
    inc h
    exx
    ROW_END
    ENDR
draw_or_end:
    ret
draw_xor:
    REPT 8
    ROW_BEGIN
    exx
    xor (hl)
    ld (hl),a
    inc h
    exx
    ROW_END
    ENDR
draw_xor_end:
    ret
erase:
    REPT 8
    ROW_BEGIN
    cpl
    exx
    and (hl)
    ld (hl),a
    inc h
    exx
    ROW_END
    ENDR
erase_end:
    ret

strips:
    defb (draw_or_end-draw_or)/8
    defw draw_or
    defb (copy_end-copy)/8
    defw copy
    defb (invert_end-invert)/8
    defw invert
    defb (draw_xor_end-draw_xor)/8
    defw draw_xor
    defb (erase_end-erase)/8
    defw erase

page0:  defb $40                    ; high byte of the screen's address
