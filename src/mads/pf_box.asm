; propfont's boxes of wrapped text (Mad-Assembler version): an optional module, for
; propfont.asm and pf_wrap.asm.
; Self-modifying: must run from RAM. Destroys A, X and Y. Not reentrant.
;
;       pf_draw_box             ; pf_x, pf_y = top left, pf_str = text, pf_box_w (word), pf_box_h
;                               ; and pf_box_step (bytes) = width, height, and pixels from one line
;                               ; to the next (0: the font's height). Draws the lines that fit ->
;                               ; A/X = the rest of the text; X = 0 when all of it is drawn
;       pf_draw_box_styled      ; the same in the current style. Only there with
;                               ; pf_style.asm
;       pf_lines                ; how many lines the last box took

        .local pf_bx

SIZE    = 128                   ; of the buffer for a line

        .def :pf_draw_box = *
        lda pf_x
        sta left
        lda pf_x+1
        sta left+1
        lda pf_y
        sta top
        lda pf_y+1
        sta top+1
        lda pf_box_step
        bne @+
        lda pf.height
@       sta step
        ldx #0
        stx pf_lines
next    ldy #0                  ; pf_str = the rest of the text
        lda (pf_str),y
        beq all
        lda pf_box_h
        cmp pf.height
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
wrap    jsr pf_wrap             ; pf_draw_box_styled changes these two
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
draw    jsr pf_draw
        inc pf_lines
        lda text
        sta pf_str
        lda text+1
        sta pf_str+1
        lda pf_box_h
        sec
        sbc step
        bcs @+
        lda #0
@       sta pf_box_h
        jmp next
full    lda pf_str
        ldx pf_str+1
        rts
all     tax
        rts

        .macro USE              ; wrap, draw
        lda #<:1
        sta wrap+1
        lda #>:1
        sta wrap+2
        lda #<:2
        sta draw+1
        lda #>:2
        sta draw+2
        .endm

        .ifdef pf_wrap_styled
        .def :pf_draw_box_styled = *
        USE pf_wrap_styled, pf_draw_styled
        jsr pf_draw_box
        pha
        USE pf_wrap, pf_draw
        pla
        rts
        .endif

        .ifdef PF_BSS
code_end = *
        org :?pf_bss
        .endif
        .def :pf_box_w = *
        .ds 2
        .def :pf_box_h = *
        .ds 1
        .def :pf_box_step = *
        .ds 1
        .def :pf_lines = *
        .ds 1
text    .ds 2
left    .ds 2
top     .ds 2
step    .ds 1
line    .ds SIZE
        .ifdef PF_BSS
        .def :?pf_bss = *
        org code_end
        .endif

        .endl
