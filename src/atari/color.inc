; The Atari's GRAPHICS 15 and 7, for ../cc65/propfont.s with -D PF_COLOR: 2 bits a pixel, so
; the 8 pixels of a column are 2 bytes. Tables turn them into two colors as they are drawn:
;   ink0, ink1    the left and right byte in the text's and the background's color
;   keep0, keep1  the bits that stay when only the text's pixels are drawn

.bss
ink0:   .res 256
ink1:   .res 256
keep0:  .res 256
keep1:  .res 256
text:   .res 1                  ; colors, four times
paper:  .res 1

.zeropage
tint:   .res 1                  ; PF_OR, PF_ERASE: the color. PF_XOR: the bits not to flip
edge0:  .res 1                  ; keep0 and keep1 of the pixels to put back
edge1:  .res 1

.code
; Build the tables that don't depend on the colors, and start with color 1 on 0
color_setup:
        ldy #0
@byte:  tya
        and #$0F
        tax
        lda expand,x
        eor #$FF
        sta keep1,y
        tya
        lsr a
        lsr a
        lsr a
        lsr a
        tax
        lda expand,x
        eor #$FF
        sta keep0,y
        iny
        bne @byte
        lda #$10
; A = the text's color * 16 + the background's, 0-3 each
pf_set_colors:
        pha
        and #3
        tax
        lda fourfold,x
        sta paper
        pla
        lsr a
        lsr a
        lsr a
        lsr a
        and #3
        tax
        lda fourfold,x
        sta text
        eor paper
        sta tmp
        ldy #15                 ; 4 pixels
@four:  lda expand,y
        and tmp
        eor paper
        ldx sixteen,y
        .repeat 16, i
        sta ink0+i,x
        .endrepeat
        sty tmp+1
        ldx tmp+1
        .repeat 16, i
        sta ink1+16*i,x
        .endrepeat
        dey
        bpl @four
        ; fall into set_tint
set_tint:                       ; for the mode
        lda text
        ldx mode
        beq @set                ; PF_OR
        cpx #PF_XOR
        bne @paper
        eor paper
        eor #$FF
        jmp @set
@paper: lda paper
@set:   sta tint
        rts

set_edges:                      ; keep = pixels to put back. Keeps Y
        ldx keep
        lda keep0,x
        sta edge0
        lda keep1,x
        sta edge1
        rts

.rodata
expand: .repeat 16, i           ; each bit twice
        .byte (i&1)*3 + (i&2)*6 + (i&4)*12 + (i&8)*24
        .endrepeat
sixteen:
        .repeat 16, i
        .byte i*16
        .endrepeat
fourfold:
        .byte $00, $55, $AA, $FF

.macro ROW_SAVE i
        lda (dst+2*(i)),y
        sta saved+(i)
        iny
        lda (dst+2*(i)),y
        sta saved+ROWS+(i)
        dey
.endmacro
.macro PUT_BACK i, was, new     ; bits in new stay as they were drawn
        lda (dst+2*(i)),y
        eor was
        and new
        eor was
        sta (dst+2*(i)),y
.endmacro
.macro ROW_RESTORE i
        PUT_BACK i, saved+(i), edge0
        iny
        PUT_BACK i, saved+ROWS+(i), edge1
        dey
.endmacro
.macro ROW_COPY i
        ldx out+(i)
        lda ink0,x
        sta (dst+2*(i)),y
        iny
        lda ink1,x
        sta (dst+2*(i)),y
        dey
.endmacro
.macro ROW_INVERT i
        lda out+(i)
        eor #$FF
        tax
        lda ink0,x
        sta (dst+2*(i)),y
        iny
        lda ink1,x
        sta (dst+2*(i)),y
        dey
.endmacro
.macro ROW_OR i                 ; PF_ERASE too, in the other color
        .local none
        ldx out+(i)
        beq none
        lda (dst+2*(i)),y
        eor tint
        and keep0,x
        eor tint
        sta (dst+2*(i)),y
        iny
        lda (dst+2*(i)),y
        eor tint
        and keep1,x
        eor tint
        sta (dst+2*(i)),y
        dey
none:
.endmacro
.macro ROW_XOR i
        .local none
        ldx out+(i)
        beq none
        lda keep0,x
        ora tint
        eor #$FF
        eor (dst+2*(i)),y
        sta (dst+2*(i)),y
        iny
        lda keep1,x
        ora tint
        eor #$FF
        eor (dst+2*(i)),y
        sta (dst+2*(i)),y
        dey
none:
.endmacro

S_SAVE    = 12
S_RESTORE = 26
S_OR      = 28
S_COPY    = 14
S_INVERT  = 17
S_XOR     = 28
