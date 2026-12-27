; Word wrap for styled text: pf_wrap with what the style adds to the widths. Apart from both,
; so that neither brings in the other.

.include "propfont.inc"
.include "pf_wrap.inc"
.import pf_i_wrap_extra, pf_i_get_style, pf_i_extra, pf_i_lead, pf_i_lean

.code
pf_wrap_styled:
        pha
        jsr pf_i_get_style
        lda pf_i_lead           ; the line gets this much wider,
        clc
        adc pf_i_lean
        eor #$FF
        sec
        adc pf_x
        sta pf_x
        bcs :+
        lda pf_x+1
        bne @high
        sta pf_x                ; not even room for that
        beq :+                  ; always
@high:  dec pf_x+1
:       lda pf_i_extra          ; and each glyph this much
        sta pf_i_wrap_extra
        pla
        jsr pf_wrap
        ldy #0
        sty pf_i_wrap_extra
        rts
