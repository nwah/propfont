* propfont: fast proportional text for the CoCo's PMODE 4, 256x192, and with the library
* propfont-coco-all the CoCo 3's modes (lwasm interface)
* Routines destroy A, B, X and CC, and keep Y, U, S and DP. Interrupts can stay on:
* pf_draw changes DP, but BASIC's interrupt handlers set their own. So must yours.

PF_VERSION_MAJOR equ 0
PF_VERSION_MINOR equ 4
PF_VERSION_PATCH equ 0

PF_SCREEN_WIDTH  equ 256
PF_SCREEN_HEIGHT equ 192

        IFNDEF PF_CORE
pf_init         IMPORT  ; X = screen. Builds tables; whole screen, PF_COPY
pf_set_screen   IMPORT  ; X = screen; keeps the tables
pf_line         IMPORT  ; B = line -> D = its address
pf_set_font     IMPORT  ; X = font
pf_set_mode     IMPORT  ; B = PF_*
pf_set_fixed    IMPORT  ; B = 1: all glyphs of the font have the same width, so measuring and
                        ; wrapping don't look each up. 0, as after pf_init: they can differ
pf_set_clip     IMPORT  ; uses pf_clip_l/r (words, right exclusive), pf_clip_t/b (bytes)
pf_draw         IMPORT  ; D = x, Y = y of the top left (signed), X = text, 0-ended
pf_text_width   IMPORT  ; X = text -> D = width in pixels
* Only with propfont-coco-all:
pf_set_graphics IMPORT  ; B = 0 for PMODE 4 or 1-4 for that HSCREEN: call it after pf_init, which
                        ; sets 0. Clips to its whole screen, and sets color 1 on 0
pf_set_colors   IMPORT  ; in HSCREEN 1, 2 and 4, B = the text's color * 16 + the background's
pf_clip_l       IMPORT
pf_clip_r       IMPORT
pf_clip_t       IMPORT
pf_clip_b       IMPORT
        ENDC

PF_OR           equ 0   ; set text pixels, keep the background
PF_COPY         equ 1   ; text and its background box (fastest)
PF_INVERT       equ 2   ; as PF_COPY, inverted
PF_XOR          equ 3   ; flip text pixels
PF_ERASE        equ 4   ; clear text pixels, keep the background

PF_MAX_HEIGHT   equ 16

* The font is a .pfc, made from a .pf by tools/pfcol.py: see docs/font-format.md
