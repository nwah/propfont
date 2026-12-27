; propfont's word wrap (z88dk-z80asm interface): an optional module, which the linker leaves
; out of programs that don't use it.
; Include propfont.inc too. Destroys AF, BC, DE and HL, and leaves IX, IY and the other set
; alone.

    GLOBAL pf_wrap          ; HL = text, DE = buffer for a line, A = its size (2-255),
                            ; BC = width in pixels -> the buffer has the next line, 0-ended;
                            ; HL = the rest of the text, or 0 when there was nothing left
    GLOBAL pf_wrap_styled   ; the same, for text in the current style (see pf_style.inc)
    GLOBAL pf_draw_box      ; HL = text, DE = x, BC = y of the top left, pf_box_w (word),
                            ; pf_box_h and pf_box_step (bytes) = width, height, and pixels from
                            ; one line to the next (0: the font's height). Draws the lines that
                            ; fit -> HL = the rest of the text, or 0 when all of it is drawn
    GLOBAL pf_draw_box_styled ; the same in the current style
    GLOBAL pf_box_w, pf_box_h, pf_box_step
    GLOBAL pf_lines         ; how many lines the last box took

    defc PF_NEWLINE = 10    ; starts a new line, as '\n' in C
