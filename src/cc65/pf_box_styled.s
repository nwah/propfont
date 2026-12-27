; pf_draw_box for styled text. Apart from it, so that plain boxes don't bring in the styles.

.include "propfont.inc"
.include "pf_style.inc"
.include "pf_wrap.inc"
.import pf_i_box_wrap, pf_i_box_draw

.macro USE wrap, draw
        lda #<wrap
        sta pf_i_box_wrap
        lda #>wrap
        sta pf_i_box_wrap+1
        lda #<draw
        sta pf_i_box_draw
        lda #>draw
        sta pf_i_box_draw+1
.endmacro

.code
pf_draw_box_styled:
        USE pf_wrap_styled, pf_draw_styled
        jsr pf_draw_box
        pha
        USE pf_wrap, pf_draw
        pla
        rts
