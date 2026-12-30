; cc65 bindings, see propfont.h

.include "propfont.inc"
.import   popa, popax
.export   _pf_init, _pf_set_screen, _pf_set_font, _pf_set_mode, _pf_set_clip
.export   _pf_draw, _pf_text_width, _pf_line, _pf_set_fixed

.ifdef __ATARI__
.export   _pf_set_stride
_pf_set_stride = pf_set_stride
.endif

.code
_pf_init:
        sta pf_ptr
        stx pf_ptr+1
        jmp pf_init

_pf_set_screen:
        sta pf_ptr
        stx pf_ptr+1
        jmp pf_set_screen

_pf_set_font:
        sta pf_ptr
        stx pf_ptr+1
        jmp pf_set_font

_pf_set_mode = pf_set_mode
_pf_set_fixed = pf_set_fixed
_pf_line = pf_line

_pf_set_clip:
        sta pf_clip_b
        jsr popax
        sta pf_clip_r
        stx pf_clip_r+1
        jsr popa
        sta pf_clip_t
        jsr popax
        sta pf_clip_l
        stx pf_clip_l+1
        jmp pf_set_clip

_pf_draw:
        sta pf_str
        stx pf_str+1
        jsr popax
        sta pf_y
        stx pf_y+1
        jsr popax
        sta pf_x
        stx pf_x+1
        jmp pf_draw

_pf_text_width:
        sta pf_str
        stx pf_str+1
        jmp pf_text_width

.if .defined(PF_ALL) .or .defined(PF_GR8) .or .defined(PF_GR15)
.export   _pf_set_graphics
_pf_set_graphics = pf_set_graphics
.endif
.if .defined(PF_ALL) .or .defined(PF_GR15)
.export   _pf_set_colors
_pf_set_colors:
        and #3
        sta pf_ptr
        jsr popa
        asl a
        asl a
        asl a
        asl a
        ora pf_ptr
        jmp pf_set_colors
.endif
