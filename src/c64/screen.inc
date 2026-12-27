; The C64's bitmap screen, for ../cc65/propfont.s: 8 pixels in a byte, in cells of 8
; lines, so the next byte of a line is 8 further on.
; dst + 8*column goes past what Y can index at column 32: from there on, dst is a page up.

.include "pixels8.inc"

SCRATCH     = 320               ; longest line in bytes, with those between its own

.macro FIRST_COLUMN             ; A = lcol. If column 32 won't be drawn, go up now.
        .local done
        cmp #33
        bcc done
        jsr page_up
done:
.endmacro

.macro COLUMN_OFFSET            ; Y = col -> Y = its offset from dst
        .local done
        lda offset,y
        tay
        bne done
        jsr half                ; column 0 or 32
done:
.endmacro

.macro NEXT_LINE                ; yy + 1, and pf_ptr = its address. Keeps X.
        .local cell, done
        lda yy+1
        bne done                ; not on the screen yet
        lda pf_ptr
        and #7
        cmp #7
        beq cell
        inc pf_ptr
        bne done                ; always
cell:   lda pf_ptr              ; to the next row of cells. Carry is set
        adc #<(320-7-1)
        sta pf_ptr
        lda pf_ptr+1
        adc #>(320-7-1)
        sta pf_ptr+1
done:   inc yy
        bne :+
        inc yy+1
:
.endmacro

.code
setup = build_tables

; Columns are drawn from left to right, each once, so column 32 comes here once.
half:   lda col
        beq up_done
page_up:                        ; keeps A, X and Y
        .repeat ROWS, i
        inc dst+2*i+1
        .endrepeat
up_done:
        rts

; A = line -> pf_ptr = its address on the screen, which starts at a multiple of 8K.
line:   tay
        ldx #0
        stx pf_ptr
        lsr a
        lsr a
        lsr a
        sta pf_ptr+1            ; row of cells * 320: * 256
        lsr a
        ror pf_ptr
        lsr a
        ror pf_ptr              ; and * 64. Carry is clear
        adc pf_ptr+1
        adc screen+1
        sta pf_ptr+1
        tya
        and #7
        ora pf_ptr
        sta pf_ptr
        rts

.rodata
offset: .repeat 40, i
        .byte <(i*8)
        .endrepeat
