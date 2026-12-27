; propfont's word wrap (ca65 interface): an optional module, which the linker leaves out of
; programs that don't use it.
; Include propfont.inc too. Destroys A, X and Y.

.global   pf_wrap          ; pf_str = text, pf_ptr = buffer for a line, A = its size (2-255),
                           ; pf_x = width in pixels -> the buffer has the next line, 0-ended;
                           ; A/X = the rest of the text. X = 0 when there was nothing left
.global   pf_wrap_styled   ; the same, for text in the current style (see pf_style.inc)
.global   pf_draw_box      ; pf_x, pf_y = top left, pf_str = text, pf_box_w (word), pf_box_h and
                           ; pf_box_step (bytes) = width, height, and pixels from one line to
                           ; the next (0: the font's height). Draws the lines that fit ->
                           ; A/X = the rest of the text; X = 0 when all of it is drawn
.global   pf_draw_box_styled ; the same in the current style
.global   pf_box_w, pf_box_h, pf_box_step
.global   pf_lines         ; how many lines the last box took

; What starts a new line, as '\n' in C
.if .defined(__ATARI__)
PF_NEWLINE = $9B
.else
PF_NEWLINE = $0D
.endif
