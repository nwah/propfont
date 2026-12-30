; propfont's word wrap, for every z88dk target. Self-modifying: must run from RAM.
; Not reentrant.

    INCLUDE "propfont.inc"
    INCLUDE "pf_wrap.inc"
    EXTERN PF_WORK, pf_i_first1, pf_i_count1, pf_i_wide_width, pf_i_pitch
    PUBLIC pf_i_wrap_extra

    INCLUDE "pf_tables.inc"
    defc GT = PF_WORK/256+TABLE_PAGES        ; the core's table of glyph widths

; During the loop: HL = text, DE = its place in the buffer, B = room left there, C =
;   bit 0: in a run of spaces
;   bit 1: there has been one: its start is in break_text and break_line
;   bit 2: there has been something else
pf_wrap:
    ld (width+1),bc
    dec a
    ld b,a
    ld a,(hl)
    or a
    jr nz,wr_start
    ld (de),a
    ld h,a
    ld l,a
    ret
wr_start:
    push hl
    push de
    push bc
    call pf_i_pitch
    pop bc
    pop de
    pop hl
    or a
    jp nz,wr_fixed
wr_own:
    ld c,0
    push hl
    ld h,c
    ld l,c
    ld (total+1),hl
    pop hl

wr_next:
    ld a,(hl)
    or a
    jr z,wr_end
    cp PF_NEWLINE
    jr z,wr_end
    cp 32
    jr nz,wr_copy
    bit 0,c
    jr nz,wr_copy
    ld (break_text+1),hl
    ld (break_line+1),de
    set 0,c
    set 1,c
wr_copy:
    inc b
    dec b
    jr z,wr_full
    dec b
    ld (de),a
    push de
    push bc
    push hl
    ld hl,pf_i_first1
    sub (hl)
    ld hl,pf_i_count1
    cp (hl)
    jr nc,wr_measured
    ld e,a
    ld d,GT
    ld a,(de)
    or a
    jr z,wr_measured
    call m,pf_i_wide_width
    ld e,a
    ld d,0
total:
    ld hl,0
    add hl,de
pf_i_wrap_extra:
    ld e,0                          ; pf_wrap_styled.asm: pixels that a glyph gets wider
    add hl,de
    ld (total+1),hl
wr_measured:
    pop hl
    pop bc
    ld a,(hl)
    cp 32
    jr z,wr_on                      ; spaces can go over the edge
    push hl
width:
    ld hl,0
    ld de,(total+1)
    or a
    sbc hl,de
    pop hl
    jr c,wr_over
    res 0,c
    set 2,c
wr_on:
    pop de
    inc hl
    inc de
    jr wr_next

wr_over:
    pop de
wr_full:
    bit 1,c
    jr nz,wr_break                  ; back to the last spaces
    bit 2,c
    jr nz,wr_cut                    ; or split the word, but take something
    inc hl
    inc de
    jr wr_cut
wr_end:
    bit 0,c
    jr z,wr_cut
wr_break:
break_text:
    ld hl,0
break_line:
    ld de,0
wr_cut:
    xor a
    ld (de),a
wr_skip:
    ld a,(hl)
    cp 32
    jr nz,wr_rest
    inc hl
    jr wr_skip
wr_rest:
    cp PF_NEWLINE
    ret nz
    inc hl
    ret

; All glyphs have the same width, A: divide, and count characters instead of adding up widths
wr_fixed:
    ld c,a
    ld a,(pf_i_wrap_extra+1)
    add a,c
    jp c,wr_own                     ; too wide for this
    push hl
    push de
    ld e,a
    ld d,0
    ld hl,(width+1)
    ld a,b                          ; A = the room that is left when the width is full
    or a
wr_divide:
    jr z,wr_divided
    sbc hl,de
    jr c,wr_divided
    dec a
    jr wr_divide
wr_divided:
    ld (least+1),a
    pop de
    pop hl
    ld c,0

wr_fnext:
    ld a,(hl)
    or a
    jr z,wr_end
    cp PF_NEWLINE
    jr z,wr_end
    cp 32
    jr z,wr_fspace
    inc b
    dec b
    jr z,wr_full
    dec b
    ld (de),a
    ld a,b
least:
    cp 0
    jr c,wr_full
    res 0,c
    set 2,c
    inc hl
    inc de
    jr wr_fnext
wr_fspace:                          ; spaces can go over the edge
    bit 0,c
    jr nz,wr_fgap
    ld (break_text+1),hl
    ld (break_line+1),de
    set 0,c
    set 1,c
wr_fgap:
    inc b
    dec b
    jr z,wr_full
    dec b
    ld (de),a
    inc hl
    inc de
    jr wr_fnext
