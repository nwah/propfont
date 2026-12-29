* propfont: fast proportional text for the CoCo's PMODE 4, 256x192, and with -DPF_COCO3=80 or
* 160 the CoCo 3's modes with that many bytes a line (lwasm interface)
* Routines destroy A, B, X and CC, and keep Y, U, S and DP. Interrupts can stay on:
* pf_draw changes DP, but BASIC's interrupt handlers set their own. So must yours.

PF_VERSION_MAJOR equ 0
PF_VERSION_MINOR equ 3
PF_VERSION_PATCH equ 2

        IFDEF PF_COCO3
PF_SCREEN_WIDTH  equ PF_COCO3*8 ; in bits: pixels in 640x192 with 2 colors
        ELSE
PF_SCREEN_WIDTH  equ 256
        ENDC
PF_SCREEN_HEIGHT equ 192        ; the CoCo 3 can have 200 or 225: set the clip rectangle

        IFNDEF PF_CORE
pf_init         IMPORT  ; X = screen. Builds tables; whole screen, PF_COPY
pf_set_screen   IMPORT  ; X = screen; keeps the tables
pf_line         IMPORT  ; B = line -> D = its address
pf_set_font     IMPORT  ; X = font
pf_set_mode     IMPORT  ; B = PF_*
pf_set_clip     IMPORT  ; uses pf_clip_l/r (words, right exclusive), pf_clip_t/b (bytes)
pf_draw         IMPORT  ; D = x, Y = y of the top left (signed), X = text, 0-ended
pf_text_width   IMPORT  ; X = text -> D = width in pixels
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
