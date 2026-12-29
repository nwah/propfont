; The Atari's GRAPHICS 8 screen, for ../cc65/propfont.s: 8 pixels in a byte, and lines
; one after the other.

.include "pixels8.inc"

SCRATCH     = 48                ; longest line in bytes

.macro FIRST_COLUMN             ; a column is its own offset from dst
.endmacro
.macro COLUMN_OFFSET
.ifdef PF_COLOR                 ; 2 bytes a column
        tya
        asl a
        tay
.endif
.endmacro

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
.ifdef PF_COLOR
        jsr build_tables
        jmp color_setup
.else
        jmp build_tables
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
