* propfont's word wrap (lwasm interface): an optional module, which the linker leaves out of
* programs that don't use it.
* Include propfont.inc too. Destroys A, B, X and CC, and keeps Y, U, S and DP.

        IFNDEF PF_WRAP_CORE
pf_wrap         IMPORT  ; X = text, U = buffer for a line, B = its size (2-255), Y = width in
                        ; pixels -> the buffer has the next line, 0-ended; D = the rest of the
                        ; text, or 0 when there was nothing left
        ENDC
        IFNDEF PF_WRAP_STYLED_CORE
pf_wrap_styled  IMPORT  ; the same, for text in the current style (see pf_style.inc)
        ENDC
        IFNDEF PF_BOX_CORE
pf_draw_box     IMPORT  ; X = text, D = x, Y = y of the top left, pf_box_w (word), pf_box_h and
                        ; pf_box_step (bytes) = width, height, and pixels from one line to the
                        ; next (0: the font's height). Draws the lines that fit -> D = the rest
                        ; of the text, or 0 when all of it is drawn
pf_box_w        IMPORT
pf_box_h        IMPORT
pf_box_step     IMPORT
pf_lines        IMPORT  ; how many lines the last box took
        ENDC
        IFNDEF PF_BOX_STYLED_CORE
pf_draw_box_styled IMPORT ; the same in the current style
        ENDC

PF_NEWLINE      equ 10  ; starts a new line, as '\n' in C
