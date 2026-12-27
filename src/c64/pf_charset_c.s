; cc65 binding of pf_from_charset, see ../cc65/propfont.h

.include "propfont.inc"
.import   popax
.export   _pf_from_charset

.code
_pf_from_charset:
        sta pf_str
        stx pf_str+1
        jsr popax
        sta pf_ptr
        stx pf_ptr+1
        jmp pf_from_charset
