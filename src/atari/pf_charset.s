; Make a proportional font from a 1K Atari character set: blank columns are
; trimmed, one is added on the right. Glyphs that use all 8 get no gap.

.include "propfont.inc"

GLYPHS = 96
SPACE  = 4                      ; width of an empty glyph

.zeropage
src:    .res 2
row:    .res 2

.bss
glyph:  .res 1
trim:   .res 1
tally:  .res 1

.code
pf_from_charset:
        ldy #3
@head:  lda header,y
        sta (pf_ptr),y
        dey
        bpl @head
        lda pf_ptr              ; past the header: widths
        clc
        adc #4
        sta pf_ptr
        bcc :+
        inc pf_ptr+1
:       lda #0
        sta glyph

@glyph: lda glyph               ; ASCII 32-95 is code 0-63, 96-127 the same
        cmp #64
        bcc :+
        adc #31                 ; carry set: +32
:       ldy #0
        sty src+1
        asl a
        rol src+1
        asl a
        rol src+1
        asl a
        rol src+1
        clc
        adc pf_str
        sta src
        lda src+1
        adc pf_str+1
        sta src+1

        lda #0                  ; columns in use
        ldy #7
@or:    ora (src),y
        dey
        bpl @or
        ldx #0
        cmp #0
        bne @lead
        lda #SPACE
        bne @store
@lead:  asl a
        bcs @width
        inx
        bne @lead
@width: ldy #1                  ; the column just shifted out, and the rest
@more:  cmp #0
        beq @gap
        iny
        asl a
        jmp @more
@gap:   cpy #8
        bcs :+
        iny
:       tya
@store: stx trim
        ldy glyph
        sta (pf_ptr),y

        lda pf_ptr
        clc
        adc #GLYPHS
        sta row
        lda pf_ptr+1
        adc #0
        sta row+1
        lda #0
        sta tally
@row:   ldy tally
        lda (src),y
        ldx trim
        beq @put
@shift: asl a
        dex
        bne @shift
@put:   ldy glyph
        sta (row),y
        lda row
        clc
        adc #GLYPHS
        sta row
        bcc :+
        inc row+1
:       inc tally
        lda tally
        cmp #8
        bne @row
        inc glyph
        lda glyph
        cmp #GLYPHS
        beq @done
        jmp @glyph
@done:  rts

.rodata
header: .byte 8, 32, GLYPHS, 7
