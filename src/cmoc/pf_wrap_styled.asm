* Word wrap for styled text: pf_wrap with what the style adds to the widths. Apart from both,
* so that neither brings in the other.

PF_WRAP_STYLED_CORE equ 1
        INCLUDE "propfont.inc"
        INCLUDE "pf_wrap.inc"

pf_i_wrap_extra IMPORT
pf_i_get_style  IMPORT
pf_i_extra      IMPORT
pf_i_lead       IMPORT
pf_i_lean       IMPORT
pf_wrap_styled  EXPORT

        SECTION code
pf_wrap_styled
        pshs    b,y
        jsr     >pf_i_get_style
        ldb     >pf_i_extra     ; each glyph gets this much wider,
        stb     >pf_i_wrap_extra
        ldb     >pf_i_lead      ; and the line this much
        addb    >pf_i_lean
        clra
        pshs    d
        tfr     y,d
        subd    ,s++
        bhs     ws_room
        ldd     #0              ; not even room for that
ws_room tfr     d,y
        ldb     ,s
        jsr     >pf_wrap
        clr     >pf_i_wrap_extra
        leas    1,s
        puls    y,pc
        ENDSECTION
