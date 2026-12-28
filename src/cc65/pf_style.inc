; propfont's text styles (ca65 interface): an optional module, which the linker leaves
; out of programs that don't use it.
; Include propfont.inc too. Every routine destroys A, X and Y.

.global   pf_set_style     ; A = the sum of the PF_ styles wanted, or PF_PLAIN
.global   pf_draw_styled   ; as pf_draw, in the current style
.global   pf_styled_width  ; as pf_text_width: pf_str = text -> A/X = width of its box

PF_PLAIN     = 0
PF_BOLD      = 1           ; each glyph over itself 1 pixel to the right, and 1 wider
PF_ITALIC    = 2           ; 1 pixel to the right for every 3 rows from the bottom
PF_UNDERLINE = 4           ; dotted, in the font's last row
PF_STRIKE    = 8           ; a line through row height/2
PF_OUTLINE   = 16          ; only the edge around each glyph, and 1 wider
PF_DIM       = 32          ; every other pixel, as a checkerboard
