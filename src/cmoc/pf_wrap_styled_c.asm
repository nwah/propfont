* cmoc binding, see pf_wrap.h. Arguments are on the stack, bytes as words.

        INCLUDE "propfont.inc"
        INCLUDE "pf_wrap.inc"

_pf_wrap_styled EXPORT

        SECTION code
_pf_wrap_styled
        pshs    u,y
        ldu     6,s
        ldb     9,s
        ldx     10,s
        ldy     12,s
        jsr     >pf_wrap_styled
        puls    u,y,pc
        ENDSECTION
