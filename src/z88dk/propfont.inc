; propfont: fast proportional text for 256x192 Z80 machines (z88dk-z80asm interface)
; For the MSX's SCREEN 2 (-D__MSX__), the ZX Spectrum (-D__SPECTRUM__) and the Coleco
; Adam (-D__ADAM__), the names that zcc +msx, +zx and +coleco -subtype=adam define.
; Routines destroy AF, BC, DE and HL, and leave IX, IY and the other set alone.
; On the MSX, pf_draw enables interrupts. The Adam needs z88dk's NMI handler.

    defc PF_VERSION_MAJOR = 0
    defc PF_VERSION_MINOR = 4
    defc PF_VERSION_PATCH = 1

IFDEF __MSX__
    defc PF_SCREEN = $0000  ; the pattern table in VRAM, as set by the BIOS ($2000 also works). In
                            ; SCREEN 5 to 8, a page: 0-3, or 0-1 in 7 and 8
ENDIF
IFDEF __ADAM__
    defc PF_SCREEN = $0000  ; the same, as set by z88dk
ENDIF
IFDEF __SPECTRUM__
    defc PF_SCREEN = $4000  ; or $C000, for a 128's second screen
ENDIF
    defc PF_SCREEN_WIDTH  = 256
    defc PF_SCREEN_HEIGHT = 192

IFNDEF PF_DRIVER
    GLOBAL pf_init          ; HL = screen, for example PF_SCREEN. Builds tables; whole screen, PF_COPY
    GLOBAL pf_set_screen    ; HL = screen; keeps the tables
    GLOBAL pf_set_font      ; HL = font
    GLOBAL pf_set_mode      ; A = PF_*
    GLOBAL pf_set_fixed     ; A = 1: all glyphs of the font have the same width, so measuring and
                            ; wrapping don't look each up. 0, as after pf_init: they can differ
    GLOBAL pf_set_clip      ; uses pf_clip_l/r (words, right exclusive, inside the screen), pf_clip_t/b (bytes)
    GLOBAL pf_draw          ; HL = text, 0-ended; DE = x, BC = y of its top left (signed)
    GLOBAL pf_text_width    ; HL = text -> HL = width in pixels
    GLOBAL pf_from_charset  ; HL = 8x8 characters 32-127 (768 bytes), DE = buffer of PF_CHARSET_SIZE
IFDEF __MSX__
    GLOBAL pf_from_full_charset ; HL = all 8x8 characters (2K), DE = buffer of PF_FULL_CHARSET_SIZE:
                            ; characters 1-255
    defc PF_FULL_CHARSET_SIZE = 4+255+255*8
; Only with propfont-msx-all.lib:
    GLOBAL pf_set_graphics  ; A = 2, 4, 5, 6, 7 or 8, the SCREEN number: call it after pf_init, which
                            ; sets 2. Clips to its whole screen, and sets the BIOS's colors
    GLOBAL pf_set_colors    ; in SCREEN 5 to 8, D = color of the text, E = the background's
ENDIF
    GLOBAL pf_clip_l, pf_clip_r, pf_clip_t, pf_clip_b
ENDIF

; The library needs 5K of RAM on a 256-byte boundary, 3K with half the shift tables or 1K
; with none (see pf_tables.inc). propfont-msx-all.lib needs 2K more, for colors. It takes its own, unless the program says where:
;   PUBLIC PF_WORK
;   defc PF_WORK = $C000

    defc PF_OR     = 0      ; set text pixels, keep the background
    defc PF_COPY   = 1      ; text and its background box (fastest)
    defc PF_INVERT = 2      ; as PF_COPY, inverted
    defc PF_XOR    = 3      ; flip text pixels
    defc PF_ERASE  = 4      ; clear text pixels, keep the background

    defc PF_CHARSET_SIZE = 4+96+96*8

; Font (.pfc, made from a .pf by tools/pfcol.py): height (1-16), first character,
; glyph count (1-255), ascent, then count widths (0-8), then the glyphs, each
; height bytes from the top, bit 7 leftmost. No pixels at or beyond a glyph's width.
;
; With glyphs wider than 8 pixels: the height has bit 7 set, and a fifth header
; byte counts the extra pieces (1-113), whose widths and bytes follow the
; glyphs'. A width of 136+k is a piece of 8 pixels that goes on to its right
; with extra piece k; the last piece of a glyph has a width of 1-8.
