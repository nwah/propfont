; propfont's word wrap, for every cc65 target. Self-modifying: must run from RAM.
; Not reentrant.
;
; The line is copied as it is measured, so Y is the place in both.

.include "propfont.inc"
.include "pf_wrap.inc"

.importzp pf_zp_free
.import pf_i_first, pf_i_count, pf_i_widths, pf_i_wide_width, pf_i_pitch
.export pf_i_wrap_extra = extra

total   = pf_zp_free            ; width so far, a word
room    = pf_zp_free+2          ; characters that go in the buffer
break   = pf_zp_free+3          ; where the last run of spaces starts, or $FF
gap     = pf_zp_free+4          ; not 0 in such a run
limit   = pf_zp_free+5          ; in fixed pitch: characters that fit in the width

.code
extra:  .byte 0                 ; pf_wrap_styled.s: pixels that a glyph gets wider

pf_wrap:
        sta room
        dec room
        jsr pf_i_pitch
        sta total
        lda pf_i_widths
        sta width
        lda pf_i_widths+1
        sta width+1
        ldy #$FF
        sty break
        iny
        sty gap
        lda (pf_str),y
        bne wr_start
        sta (pf_ptr),y
        tax
        rts

wr_start: lda total
        beq wr_own
        jmp wr_fixed
wr_own: sty total
        sty total+1

wr_next:  lda (pf_str),y
        beq wr_end
        cmp #PF_NEWLINE
        beq wr_end
        cmp #32
        bne wr_copy
        ldx gap
        bne wr_copy
        sty break
        inc gap
wr_copy:  cpy room
        bcs wr_full
        sta (pf_ptr),y
        sec
        sbc pf_i_first
        cmp pf_i_count
        bcs wr_fits
        tax
width = *+1
        lda $FFFF,x
        beq wr_fits
        bpl :+
        jsr pf_i_wide_width
:       clc
        adc extra
        bcc :+
        inc total+1
        clc
:       adc total
        sta total
        bcc wr_fits
        inc total+1
wr_fits:  lda (pf_str),y
        cmp #32                 ; spaces can go over the edge
        beq wr_on
        lda pf_x
        cmp total
        lda pf_x+1
        sbc total+1
        bcc wr_full
        lda #0
        sta gap
wr_on:    iny
        bne wr_next               ; always: room is at most 254

wr_full:  ldx break               ; back to the last spaces
        inx
        bne wr_break
        tya                     ; or split the word, but take something
        bne wr_cut
        iny
        bne wr_cut                ; always
wr_end:   lda gap
        beq wr_cut
wr_break: ldy break
wr_cut:   lda #0
        sta (pf_ptr),y
wr_skip:  lda (pf_str),y
        cmp #32
        bne wr_rest
        jsr wr_more
        bne wr_skip               ; always
wr_rest:  cmp #PF_NEWLINE
        bne :+
        jsr wr_more
:       tya
        ldx pf_str+1
        clc
        adc pf_str
        bcc :+
        inx
:       rts
wr_more:  iny
        bne :+
        inc pf_str+1
:       rts

; All glyphs have the same width: divide, and count characters instead of adding up widths
wr_fixed: clc
        adc extra
        bcc :+
        jmp wr_own              ; too wide for this
:       sta total
        ldx #0
        lda pf_x
wr_divide: sec
        sbc total
        bcs wr_goes
        ldy pf_x+1
        beq wr_divided
        dec pf_x+1
wr_goes: inx
        cpx #255                ; more than a line has
        bcc wr_divide
wr_divided: stx limit
        ldy #0
wr_fnext: lda (pf_str),y
        beq wr_end
        cmp #PF_NEWLINE
        beq wr_end
        cmp #32
        bne wr_fcopy
        ldx gap
        bne wr_fcopy
        sty break
        inc gap
wr_fcopy: cpy room
        bcs wr_full
        sta (pf_ptr),y
        cmp #32                 ; spaces can go over the edge
        beq wr_fon
        cpy limit
        bcs wr_full
        ldx #0
        stx gap
wr_fon: iny
        bne wr_fnext            ; always: room is at most 254
