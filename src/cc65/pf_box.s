; Wrapped text in a box, for every cc65 target: pf_wrap and pf_draw for each line that fits.
; Self-modifying: must run from RAM. Not reentrant.

.include "propfont.inc"
.include "pf_wrap.inc"
.import pf_i_height
.export pf_i_box_wrap = wrap+1, pf_i_box_draw = draw+1

SIZE = 128

.bss
pf_box_w: .res 2
pf_box_h: .res 1
pf_box_step: .res 1
pf_lines: .res 1
text:   .res 2
left:   .res 2
top:    .res 2
step:   .res 1
line:   .res SIZE

.code
pf_draw_box:
        lda pf_x
        sta left
        lda pf_x+1
        sta left+1
        lda pf_y
        sta top
        lda pf_y+1
        sta top+1
        lda pf_box_step
        bne :+
        lda pf_i_height
:       sta step
        ldx #0
        stx pf_lines
next:   ldy #0                  ; pf_str = the rest of the text
        lda (pf_str),y
        beq all
        lda pf_box_h
        cmp pf_i_height
        bcc full
        lda #<line
        sta pf_ptr
        lda #>line
        sta pf_ptr+1
        lda pf_box_w
        sta pf_x
        lda pf_box_w+1
        sta pf_x+1
        lda #SIZE
wrap:   jsr pf_wrap             ; pf_box_styled.s changes these two
        sta text
        stx text+1
        lda left
        sta pf_x
        lda left+1
        sta pf_x+1
        lda top
        sta pf_y
        clc
        adc step
        sta top
        lda top+1
        sta pf_y+1
        adc #0
        sta top+1
        lda #<line
        sta pf_str
        lda #>line
        sta pf_str+1
draw:   jsr pf_draw
        inc pf_lines
        lda text
        sta pf_str
        lda text+1
        sta pf_str+1
        lda pf_box_h
        sec
        sbc step
        bcs :+
        lda #0
:       sta pf_box_h
        jmp next
full:   lda pf_str
        ldx pf_str+1
        rts
all:    tax
        rts
