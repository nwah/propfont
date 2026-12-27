* pf_draw_box for styled text. Apart from it, so that plain boxes don't bring in the styles.

PF_BOX_STYLED_CORE equ 1
        INCLUDE "propfont.inc"
        INCLUDE "pf_style.inc"
        INCLUDE "pf_wrap.inc"

pf_i_box_wrap   IMPORT
pf_i_box_draw   IMPORT
pf_draw_box_styled EXPORT

        SECTION code
pf_draw_box_styled
        pshs    d
        ldd     #pf_wrap_styled
        std     >pf_i_box_wrap+1
        ldd     #pf_draw_styled
        std     >pf_i_box_draw+1
        puls    d
        jsr     >pf_draw_box
        ldx     #pf_wrap
        stx     >pf_i_box_wrap+1
        ldx     #pf_draw
        stx     >pf_i_box_draw+1
        rts
        ENDSECTION
