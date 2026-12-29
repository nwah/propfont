; The MSX2's SCREEN 5, for ../z88dk/propfont.asm: 256x212, 4 bits a pixel. A line is 128 bytes, so
; a strip is 4 bytes a row. The address on the VDP's port is 14 bits: register 14 has the rest,
; which changes at line 128. A cell of 8 lines never crosses that.
; PF_WORK has 2K more: 4 pages that turn a byte of 8 pixels into the 4 bytes in the text's and
; background's color, and 4 that turn it into a mask.
; DE' is the address on the screen while a strip is drawn directly.

    defc DATA  = $98
    defc CTRL  = $99
    defc DIRECT_FROM  = 0
    defc DIRECT_MODES = 5
    defc INK   = PF_WORK/256+TABLE_PAGES+4
    defc MASK  = INK+4
    PUBLIC pf_set_colors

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
    push iy
    exx
ENDM
MACRO SCREEN_LEAVE
    xor a                           ; as the BIOS expects it
    call set_bank
    exx
    pop iy
    pop bc
    pop de
    pop hl
    exx
ENDM
MACRO CELL1
    exx
    ld de,(first)
    ld a,(column+1)
    add a,a
    add a,a
    or e
    ld e,a
    ld c,DATA
    ld a,(bank)
    call set_bank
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

pf_set_screen:                      ; L = page, 0-3
    ld a,l
    add a,a
    ld (page0),a
    ret

place:
    ld c,a
    rrca
    and $3F
    or $40
    ld d,a
    ld a,c
    rrca
    and $80
    ld e,a
    ld (first),de
    ld a,c
    rlca
    and 1
    ld hl,page0
    or (hl)
    ld (bank),a

; How change is to draw in this mode
    ld a,(mode)
    cp PF_XOR
    ld hl,ch_flip
    jr z,pl_kind
    ld hl,ch_set
    or a
    ld a,(ink)                      ; PF_OR
    jr z,pl_color
    ld a,(paper)                    ; PF_ERASE. The others don't use it
pl_color:
    ld (set1+1),a
    ld (set2+1),a
    ld (set3+1),a
    ld (set4+1),a
pl_kind:
    ld (ch_jump+1),hl
    ret

next_bank:                          ; line 128. Destroys A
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

; A row: A = 8 pixels. OUTI steps L, and H too after $FF, but H is set for each
MACRO SEND
    exx
    ld l,a
    SET_ADDRESS
    ld h,INK
    outi
    dec l
    ld h,INK+1
    outi
    dec l
    ld h,INK+2
    outi
    dec l
    ld h,INK+3
    outi
    ld a,e
    add a,$80
    ld e,a
    jr nc,ASMPC+3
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

through:                            ; the modes that leave pixels as they are
    REPT 8
    ROW_BEGIN
    exx
    or a
    call nz,change
    ld a,e
    add a,$80
    ld e,a
    jr nc,ASMPC+3
    inc d
    exx
    ROW_END
    ENDR
through_end:
    ret

; Change a row's pixels where A has bits. The old ones go in B, C and IY. Not for column 31,
; where reading steps register 14: that is always an edge.
change:
    ld l,a
    ld a,e
    di
    out (CTRL),a
    ld a,d
    and $3F
    ei
    out (CTRL),a
    ld h,MASK                       ; reads must be 25 T-states apart or so: 17 is too fast
    nop
    in a,(DATA)
    ld iyh,a
    nop
    in a,(DATA)
    ld iyl,a
    nop
    in a,(DATA)
    ld b,a
    nop
    nop
    in a,(DATA)
    ld c,a
    SET_ADDRESS
ch_jump:
    jp 0
MACRO SET_PIXELS was                ; to the color in A
    xor was
    and (hl)
    xor was
    out (DATA),a
    inc h
ENDM
ch_set:
set1:
    ld a,0
    SET_PIXELS iyh
set2:
    ld a,0
    SET_PIXELS iyl
set3:
    ld a,0
    SET_PIXELS b
set4:
    ld a,0
    SET_PIXELS c
    ret
MACRO FLIP_PIXELS was
    and (hl)
    xor was
    out (DATA),a
    inc h
ENDM
ch_flip:
flip1:
    ld a,0
    FLIP_PIXELS iyh
flip2:
    ld a,0
    FLIP_PIXELS iyl
flip3:
    ld a,0
    FLIP_PIXELS b
flip4:
    ld a,0
    FLIP_PIXELS c
    ret

strips:
    defb (through_end-through)/8
    defw through
    defb (copy_end-copy)/8
    defw copy
    defb (invert_end-invert)/8
    defw invert
    defb (through_end-through)/8
    defw through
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
    ld de,(first)
    ld a,(column+1)
    add a,a
    add a,a
    or e
    ld e,a
    ld a,(bank)
    call set_bank
    ld a,(rows)
    ld b,a
    ld hl,OUTB
bl_row:
    push bc
    push hl
    push de
    ld c,(hl)
    ld a,c
rule_r:
    or 0
rule_m:
    and 0
    jp z,bl_next
    ld b,a                          ; the pixels to change
    ld a,c
rule_p:
    and 0
rule_q:
    xor 0
    ld c,a                          ; their color
    res 6,d                         ; for reading
    SET_ADDRESS
    ld hl,old
    REPT 4
    in a,(DATA)
    ld (hl),a
    inc hl
    ENDR
    set 6,d
    ld a,e                          ; reading up to the end of a bank steps register 14
    cp $FC
    ld a,(now)
    call z,set_bank
    SET_ADDRESS
    ld de,old
bl_jump:
    jp 0
MACRO CHANGE                        ; A = what differs, to where the mask allows it
    and (hl)
    ex de,hl
    xor (hl)
    inc hl
    ex de,hl
    out (DATA),a
ENDM
MACRO BLEND_SET pair
    ld a,(de)
    ld l,c
    ld h,INK+pair
    xor (hl)
    ld l,b
    ld h,MASK+pair
    CHANGE
ENDM
MACRO BLEND_FLIP pair
    ld l,b
    ld h,MASK+pair
    ld a,(flip)
    CHANGE
ENDM
bl_set:
    BLEND_SET 0
    BLEND_SET 1
    BLEND_SET 2
    BLEND_SET 3
    jp bl_next
bl_flip:
    BLEND_FLIP 0
    BLEND_FLIP 1
    BLEND_FLIP 2
    BLEND_FLIP 3
bl_next:
    pop de
    pop hl
    pop bc
    inc l
    ld a,e
    add a,$80
    ld e,a
    jr nc,bl_same
    inc d
    bit 7,d
    call nz,next_bank
bl_same:
    dec b
    jp nz,bl_row
    ret

rules:                              ; P, Q, R
    defb $00,$FF,$00                ; OR: the text's color, where there is text
    defb $FF,$00,$FF                ; COPY
    defb $FF,$FF,$FF                ; INVERT
    defb $00,$00,$00                ; XOR: only R counts
    defb $00,$00,$00                ; ERASE: the background's color, where there is text

; A = text's color * 16 + background's. pf_init makes them white on blue. Destroys AF, BC, DE, HL.
; PF_XOR swaps these two colors, and others as it goes.
pf_set_colors:
    ld c,a
    and $0F
    ld b,a
    rlca
    rlca
    rlca
    rlca
    or b
    ld (paper),a                    ; twice, for two pixels
    ld b,a
    ld a,c
    and $F0
    ld c,a
    rrca
    rrca
    rrca
    rrca
    or c
    ld (ink),a
    ld c,a
    xor b
    ld (flip),a
    ld (flip1+1),a
    ld (flip2+1),a
    ld (flip3+1),a
    ld (flip4+1),a
    ld d,INK

; Make 4 pages from D, for a byte's 4 pairs of pixels. B = 2 pixels of 0, C = of 1
pages:
    ld hl,pairs
    ld (hl),b                       ; 00
    inc hl
    ld a,b
    xor c
    and $0F
    xor b
    ld (hl),a                       ; 01
    inc hl
    ld a,b
    xor c
    and $F0
    xor b
    ld (hl),a                       ; 10
    inc hl
    ld (hl),c                       ; 11
    ld c,64                         ; how often each comes in a row
pg_page:
    ld e,0
    ld hl,pairs
pg_pair:
    ld a,(hl)
    inc hl
    ld b,c
pg_same:
    ld (de),a
    inc e
    djnz pg_same
    ld a,c
    add a,a
    add a,a
    cp e
    jr nz,pg_pair
    ld a,e                          ; then the page repeats that, but the first is full
    or a
    jr z,pg_full
    push bc
    ld l,0
    ld h,d
    neg
    ld c,a
    ld b,0
    ldir                            ; DE ends at the next page
    pop bc
    dec d
pg_full:
    inc d
    srl c
    srl c
    jr nz,pg_page
    ret

set_up:                             ; for pf_init
    ld bc,$00FF
    ld d,MASK
    call pages
    ld a,$F4
    jp pf_set_colors

first:  defw 0                      ; the address of the first line's column 0
bank:   defb 0                      ; and register 14 for it
page0:  defb 0
now:    defb 0                      ; what register 14 is
ink:    defb 0                      ; colors, twice
paper:  defb 0
flip:   defb 0
pairs:  defs 4
old:    defs 4
