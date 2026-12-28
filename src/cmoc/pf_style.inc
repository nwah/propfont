* propfont's text styles (lwasm interface): an optional module, which the linker leaves
* out of programs that don't use it.
* Include propfont.inc too. Routines destroy A, B, X and CC, and keep Y, U, S and DP.

        IFNDEF PF_STYLE_CORE
pf_set_style    IMPORT  ; B = the sum of the PF_ styles wanted, or PF_PLAIN
pf_draw_styled  IMPORT  ; as pf_draw, in the current style
pf_styled_width IMPORT  ; as pf_text_width: X = text -> D = width of its box
        ENDC

PF_PLAIN        equ 0
PF_BOLD         equ 1   ; each glyph over itself 1 pixel to the right, and 1 wider
PF_ITALIC       equ 2   ; 1 pixel to the right for every 3 rows from the bottom
PF_UNDERLINE    equ 4   ; dotted, in the font's last row
PF_STRIKE       equ 8   ; a line through row height/2
PF_OUTLINE      equ 16  ; only the edge around each glyph, and 1 wider
PF_DIM          equ 32  ; every other pixel, as a checkerboard
