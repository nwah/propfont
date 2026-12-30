; propfont: fast proportional text for 1-bit-per-pixel screens (ca65 interface)
; For the Atari's GRAPHICS 8, the Apple II's hi-res and the C64's bitmap mode:
; ca65 -t says which.
; Every routine destroys A, X and Y. Set the zero-page parameters, then JSR.

PF_VERSION_MAJOR = 0
PF_VERSION_MINOR = 4
PF_VERSION_PATCH = 1

.if .defined(__ATARI__)
PF_SCREEN_WIDTH  = 320
; Only with propfont-atari-all.lib:
.global   pf_set_graphics  ; A = 6, 7, 8, 14 or 15, the mode's GRAPHICS number: call it after
                           ; pf_init, which sets 8. Clips to its whole screen
.global   pf_set_colors    ; in 7 and 15, A = the text's color * 16 + the background's. pf_init
                           ; sets $10
PF_SCREEN_HEIGHT = 192
.global   pf_set_stride    ; A = bytes per line (max 48); pf_init sets 40
.global   pf_from_charset  ; pf_ptr = 868-byte buffer, pf_str = 1K Atari character set
PF_CHARSET_SIZE  = 4+96+96*8
.global   pf_from_intl_charset ; the same for an international set, 1156-byte buffer:
                           ; characters 1-128. Code 0 (a acute) is 128, as 0 ends a string
PF_INTL_CHARSET_SIZE = 4+128+128*8
.elseif .defined(__APPLE2__)
PF_SCREEN_WIDTH  = 280
PF_SCREEN_HEIGHT = 192
.elseif .defined(__C64__)
PF_SCREEN_WIDTH  = 320
PF_SCREEN_HEIGHT = 200
.global   pf_from_charset  ; pf_ptr = 1687-byte buffer, pf_str = C64 character set with
                           ; lowercase; the ROM's is at $D800. The font is in PETSCII order
PF_CHARSET_SIZE  = 4+187+187*8
.else
.fatal "propfont: no support for this target (use ca65 -t atari, -t apple2 or -t c64)"
.endif

.globalzp pf_ptr, pf_str, pf_x, pf_y
.global   pf_init          ; pf_ptr = screen. Builds tables.
.global   pf_set_screen    ; pf_ptr = screen; keeps the tables
.global   pf_line          ; A = line, from 0 -> A/X = its address
.global   pf_set_font      ; pf_ptr = font
.global   pf_set_fixed     ; A = 1: all glyphs of the font have the same width, so measuring and
                           ; wrapping don't look each up. 0, as after pf_init: they can differ
.global   pf_set_mode      ; A = PF_*
.global   pf_set_clip      ; uses pf_clip_l/r (words, right exclusive), pf_clip_t/b (bytes)
.global   pf_draw          ; pf_x, pf_y (signed words) = top left, pf_str = text, 0-ended
.global   pf_text_width    ; pf_str = text -> A/X = width in pixels
.global   pf_clip_l, pf_clip_r, pf_clip_t, pf_clip_b

PF_OR     = 0              ; set text pixels, keep the background
PF_COPY   = 1              ; text and its background box (fastest)
PF_INVERT = 2              ; as PF_COPY, inverted
PF_XOR    = 3              ; flip text pixels
PF_ERASE  = 4              ; clear text pixels, keep the background

; ca65 -t c64 makes strings PETSCII: use a font in that order, see tools/pfpet.py.

; Apple II: PF_COPY and PF_INVERT clear bit 7 of the bytes they write, the others keep it.

PF_MAX_HEIGHT   = 16

; Font: height (1-16), first character, glyph count (1-255), ascent, then count
; widths (0-N), then for each row from the top, count bytes (one per glyph).
; No pixels at or beyond a glyph's width.
;   Atari, C64: N = 8, bit 7 leftmost: a .pf font
;   Apple II:   N = 7, bit 0 leftmost: a .pf7 font, made from a .pf by tools/pf7.py
;
; With glyphs wider than N pixels: the height has bit 7 set, and a fifth header
; byte counts the extra pieces (1-113). The widths and each row then have
; count + extra bytes. A width of 128+N+k is a piece of N pixels that goes on to
; its right with extra piece k; the last piece of a glyph has a width of 1-N.
; count + extra is at most 255, and so is the width of a glyph.
