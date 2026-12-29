; The MSX2's SCREEN 5, for ../z88dk/propfont.asm: 256x212, 4 bits a pixel. A line is 128 bytes, so
; a strip is 4 bytes a row. The address on the VDP's port is 14 bits: register 14 has the rest,
; which changes at line 128. A cell of 8 lines never crosses that.
; PF_COLORS is 2K at a multiple of 256: 4 pages that turn a byte of 8 pixels into the 4 bytes in
; the text's and background's color, and 4 that turn it into a mask.
; DE' is the address on the screen while a strip is drawn directly.

    defc DATA  = $98
    defc CTRL  = $99
    defc DIRECT_FROM  = PF_COPY     ; and PF_INVERT
    defc DIRECT_MODES = 2
    defc INK   = PF_COLORS/256
    defc MASK  = INK+4
    EXTERN PF_COLORS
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

strips:
    defb 0                          ; not drawn directly
    defw copy
    defb (copy_end-copy)/8
    defw copy
    defb (invert_end-invert)/8
    defw invert
    defb 0
    defw copy
    defb 0
    defw copy

; The rest reads the screen. Each row has the pixels to change, and what they change to:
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

; A = text's color * 16 + background's. Call it after pf_init. Destroys all but IX and IY.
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
    ld b,a                          ; background, twice
    ld a,c
    and $F0
    ld c,a
    rrca
    rrca
    rrca
    rrca
    or c
    xor b
    ld c,a                          ; what makes it the text's
    ld (flip),a
    push bc
    ld l,0
sc_byte:
    ld h,MASK
    ld c,l
    ld b,4
sc_pair:
    xor a
    rlc c
    jr nc,sc_left
    or $F0
sc_left:
    rlc c
    jr nc,sc_right
    or $0F
sc_right:
    ld (hl),a
    inc h
    djnz sc_pair
    inc l
    jr nz,sc_byte
    pop bc
    ld hl,MASK*256
    ld de,INK*256
sc_ink:
    ld a,(hl)
    and c
    xor b
    ld (de),a
    inc hl
    inc e
    jr nz,sc_ink
    inc d
    ld a,d
    cp INK+4
    jr nz,sc_ink
    ret

first:  defw 0                      ; the address of the first line's column 0
bank:   defb 0                      ; and register 14 for it
page0:  defb 0
now:    defb 0                      ; what register 14 is
flip:   defb 0
old:    defs 4
