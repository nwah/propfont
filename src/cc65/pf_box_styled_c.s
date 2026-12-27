; cc65 binding, see pf_wrap.h

.include "propfont.inc"
.include "pf_wrap.inc"
.import   pf_i_box_args
.export   _pf_draw_box_styled

.code
_pf_draw_box_styled:
        jsr pf_i_box_args
        jmp pf_draw_box_styled
