; propfont's text styles (z88dk-z80asm interface): an optional module, which the linker
; leaves out of programs that don't use it.
; Include propfont.inc too. Routines destroy AF, BC, DE and HL, and leave IX, IY and the
; other set alone.

    GLOBAL pf_set_style     ; A = the sum of the PF_ styles wanted, or PF_PLAIN
    GLOBAL pf_draw_styled   ; as pf_draw, in the current style
    GLOBAL pf_styled_width  ; as pf_text_width: HL = text -> HL = width of its box

    defc PF_PLAIN     = 0
    defc PF_BOLD      = 1   ; each glyph over itself 1 pixel to the right, and 1 wider
    defc PF_ITALIC    = 2   ; 1 pixel to the right for every 3 rows from the bottom
    defc PF_UNDERLINE = 4   ; dotted, in the font's last row
    defc PF_STRIKE    = 8   ; a line through row height/2
    defc PF_OUTLINE   = 16  ; only the edge around each glyph, and 1 wider
    defc PF_DIM       = 32  ; every other pixel, as a checkerboard
