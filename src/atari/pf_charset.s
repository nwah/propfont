; Make a proportional font from a 1K Atari character set: blank columns are
; trimmed, one is added on the right. Glyphs that use all 8 get no gap.
;
; pf_from_charset makes characters 32-127. pf_from_intl_charset makes 1-128, for
; the international character set: its a acute is code 0, which ends a string, so
; the font has it as 128 (0 in inverse video).

.include "propfont.inc"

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
pf_from_intl_charset:
        ldx #7
        bne make
pf_from_charset:
        ldx #3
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

@glyph: lda code                ; its place in the set: 0-31 are at 64, 32-95 at 0,
        and #$7F                ; 96-127 at 96
        cmp #96
        bcs :+
        adc #64
        cmp #96
        bcc :+
        sbc #96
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

.rodata
headers: .byte 8, 32, 96, 7
        .byte 8, 1, 128, 7
