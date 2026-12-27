; cc65 bindings, see pf_style.h

.include "propfont.inc"
.include "pf_style.inc"
.import   popax
.export   _pf_set_style, _pf_draw_styled, _pf_styled_width

.code
_pf_set_style = pf_set_style

_pf_draw_styled:
        sta pf_str
        stx pf_str+1
        jsr popax
        sta pf_y
        stx pf_y+1
        jsr popax
        sta pf_x
        stx pf_x+1
        jmp pf_draw_styled

_pf_styled_width:
        sta pf_str
        stx pf_str+1
        jmp pf_styled_width
