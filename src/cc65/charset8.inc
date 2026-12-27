; Makes a proportional font from 8x8 characters, for the machines' pf_charset.s: blank
; columns are trimmed, one is added on the right. Glyphs that use all 8 get no gap.
;
; They call make with X = the last byte of a font header in headers, and have
;   locate: A = character -> src = its 8 rows, carry clear;
;           or, if there is none, src = 8 zeros, carry set: it gets no width

SPACE  = 4                      ; width of an empty glyph

.zeropage
src:    .res 2
row:    .res 2

.bss
glyph:  .res 1
code:   .res 1                  ; its character
count:  .res 1
trim:   .res 1
tally:  .res 1

.code
make:   ldy #3
@head:  lda headers,x
        sta (pf_ptr),y
        dex
        dey
        bpl @head
        ldy #1
        lda (pf_ptr),y
        sta code
        iny
        lda (pf_ptr),y
        sta count
        lda pf_ptr              ; past the header: widths
        clc
        adc #4
        sta pf_ptr
        bcc :+
        inc pf_ptr+1
:       lda #0
        sta glyph

@glyph: lda code
        jsr locate
        ldx #0
        txa
        bcs @store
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
        adc count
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
        adc count
        sta row
        bcc :+
        inc row+1
:       inc tally
        lda tally
        cmp #8
        bne @row
        inc code
        inc glyph
        lda glyph
        cmp count
        beq @done
        jmp @glyph
@done:  rts
