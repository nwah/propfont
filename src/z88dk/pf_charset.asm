; Make a proportional font from 8x8 characters: blank columns are trimmed, one is
; added on the right. Glyphs that use all 8 get no gap.
;
; pf_from_charset makes characters 32-127. pf_from_full_charset, for the MSX, makes
; 1-255 from a whole set, whatever the country: code 0 ends a string.

    INCLUDE "propfont.inc"

    defc SPACE  = 4                 ; width of an empty glyph

IFDEF __MSX__
pf_from_full_charset:
    ld bc,8                         ; skip code 0
    add hl,bc
    push hl
    ld hl,full_header
    jr make
ENDIF
pf_from_charset:
    push hl
    ld hl,header
make:
    ld bc,4
    ldir
    ld (width+1),de                 ; the widths, then the glyphs
    dec hl
    dec hl
    ld c,(hl)                       ; count
    ld h,b
    ld l,c
    add hl,de
    ex de,hl
    pop hl
    ld b,c
glyph:
    push bc
    push hl
    ld b,8
    xor a
used:                               ; columns in use
    or (hl)
    inc hl
    djnz used
    pop hl
    ld bc,SPACE*256                 ; B = width, C = columns to trim
    or a
    jr z,width_known
    dec c
lead:
    inc c
    add a,a
    jr nc,lead
    ld b,1                          ; the column just shifted out, and the rest
more:
    or a
    jr z,gap
    inc b
    add a,a
    jr more
gap:
    ld a,b
    cp 8
    jr nc,width_known
    inc b
width_known:
    ld a,b
width:
    ld (0),a
    push hl
    ld hl,width+1
    inc (hl)
    jr nz,same_page
    inc hl
    inc (hl)
same_page:
    pop hl
    ld b,8
row:
    push bc
    ld a,(hl)
    inc hl
    ld b,c
    inc b
    jr trimmed
trim:
    add a,a
trimmed:
    djnz trim
    ld (de),a
    inc de
    pop bc
    djnz row
    pop bc
    djnz glyph
    ret

header: defb 8, 32, 96, 7
IFDEF __MSX__
full_header: defb 8, 1, 255, 7
ENDIF
