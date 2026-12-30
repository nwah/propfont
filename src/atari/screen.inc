; The Atari's bitmap screens, for ../cc65/propfont.s: lines one after the other, and 8 pixels in
; a byte in GRAPHICS 8, 14 and 6, or in 2 bytes in GRAPHICS 15 and 7 (see color.inc).

.include "pixels8.inc"

SCRATCH     = 48                ; longest line in bytes

.macro FIRST_COLUMN             ; a column is its own offset from dst
.endmacro
.macro COLUMN_OFFSET
.if COLOR                       ; 2 bytes a column
        tya
.if MONO
        .ident(.sprintf("double%d", doubles)) = *
        doubles .set doubles+1
.endif
        asl a                   ; or NOP
        tay
.endif
.endmacro
doubles .set 0

.macro NEXT_LINE                ; yy + 1, and pf_ptr = its address. Keeps X.
        lda yy+1
        bne :+                  ; not on the screen yet
        lda pf_ptr
        clc
        adc stride
        sta pf_ptr
        bcc :+
        inc pf_ptr+1
:       inc yy
        bne :+
        inc yy+1
:
.endmacro

.bss
stride: .res 1

.code
; Build the tables from page X on.
setup:  lda #40
        sta stride
.if COLOR
        jsr build_tables
.if MONO
        lda #0
        jsr set_bits
.endif
        jmp color_setup
.else
        jmp build_tables
.endif

.if .defined(PF_ALL) .or .defined(PF_GR8) .or .defined(PF_GR15)
; A = the mode's number, also with 16 or 32 added: its line length, and all of it to draw in
pf_set_graphics:
        and #15
        ldx #MODES-1
@find:  cmp numbers,x
        beq @found
        dex
        bpl @find
        rts                     ; not one of them
@found: lda strides,x
        sta stride
        lda #0
        sta pf_clip_l
        sta pf_clip_l+1
        sta pf_clip_t
        sta pf_clip_r+1
        lda heights,x
        sta pf_clip_b
        lda widths,x
        sta pf_clip_r
        cmp #<320
        bne :+
        inc pf_clip_r+1
:
.if COLOR .and MONO
        lda colored,x
        jsr set_bits
.endif
        jsr pf_set_clip
        lda mode
        jmp pf_set_mode

.rodata
numbers:                        ; GRAPHICS
.if MONO
        .byte 6, 8, 14
.endif
.if COLOR
        .byte 7, 15
.endif
MODES = * - numbers
strides:
.if MONO
        .byte 20, 40, 20
.endif
.if COLOR
        .byte 40, 40
.endif
heights:
.if MONO
        .byte 96, 192, 192
.endif
.if COLOR
        .byte 96, 192
.endif
widths:
.if MONO
        .byte 160, <320, 160
.endif
.if COLOR
        .byte 160, 160
.endif
.if COLOR .and MONO
colored:
        .byte 0, 0, 0, 1, 1
.endif
.code
.endif

.if COLOR .and MONO
set_bits:                       ; A = 1 for 2 bits a pixel, 0 for 1. Keeps X
        sta bits
        tay
        lda doubling,y
        sta double0
        sta double1
        sta double2
        sta double3
        rts
.rodata
doubling:
        .byte $EA, $0A          ; NOP, ASL A
.code
.endif

pf_set_stride:
        sta stride
        rts

; A = line -> pf_ptr = its address on the screen. Destroys tmp.
line:   sta tmp
        lda #0                  ; A:pf_ptr = line * stride
        sta pf_ptr
        ldx #8
@mul:   asl pf_ptr
        rol a
        asl tmp
        bcc :+
        pha
        lda pf_ptr
        clc
        adc stride
        sta pf_ptr
        pla
        adc #0
:       dex
        bne @mul
        tay
        lda pf_ptr
        clc
        adc screen
        sta pf_ptr
        tya
        adc screen+1
        sta pf_ptr+1
        rts
