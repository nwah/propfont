; cc65 binding, see pf_wrap.h

.include "propfont.inc"
.include "pf_wrap.inc"
.import   pf_i_wrap_args
.export   _pf_wrap_styled

.code
_pf_wrap_styled:
        jsr pf_i_wrap_args
        jmp pf_wrap_styled
