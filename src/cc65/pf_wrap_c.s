; cc65 bindings, see pf_wrap.h

.include "propfont.inc"
.include "pf_wrap.inc"
.import   popa, popax
.export   _pf_wrap, pf_i_wrap_args

.code
_pf_wrap:
        jsr pf_i_wrap_args
        jmp pf_wrap

pf_i_wrap_args:                 ; -> the parameters
        sta pf_x
        stx pf_x+1
        jsr popax
        sta pf_str
        stx pf_str+1
        jsr popa
        pha
        jsr popax
        sta pf_ptr
        stx pf_ptr+1
        pla
        rts
