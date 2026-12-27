; cc65 bindings, see pf_wrap.h

.include "propfont.inc"
.include "pf_wrap.inc"
.import   popa, popax
.export   _pf_draw_box, pf_i_box_args
.export   _pf_lines = pf_lines

.code
_pf_draw_box:
        jsr pf_i_box_args
        jmp pf_draw_box

pf_i_box_args:                  ; -> the parameters
        sta pf_str
        stx pf_str+1
        jsr popa
        sta pf_box_step
        jsr popa
        sta pf_box_h
        jsr popax
        sta pf_box_w
        stx pf_box_w+1
        jsr popax
        sta pf_y
        stx pf_y+1
        jsr popax
        sta pf_x
        stx pf_x+1
        rts
