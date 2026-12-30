; Runs the cases in cases.inc under sim65: see run_wrap.py. With BOX, for pf_draw_box; with
; NOOUT, it writes nothing.
.include "propfont.inc"
.include "pf_style.inc"
.include "pf_wrap.inc"
.import exit
.importzp c_sp
.export startup
_write = $FFF7
.ifdef __APPLE2__
SIZE = $2000
.elseif .defined(__C64__)
SIZE = $2000
.else
SIZE = 7680
.endif

.zeropage
p:      .res 2
q:      .res 2

.segment "STARTUP"
startup:
        cld
        ldx #$FF
        txs
        lda #<screen            ; the pattern a*37 + (a>>8)*11 + 5
        sta q
        sta pf_ptr
        lda #>screen
        sta q+1
        sta pf_ptr+1
        ldx #>SIZE
        ldy #0
        lda #5
fill:   sta (q),y
        clc
        adc #37
        iny
        bne fill
        clc
        adc #11
        inc q+1
        dex
        bne fill
        jsr pf_init
.ifdef FIXED
        lda #1
        jsr pf_set_fixed
.endif
        lda cases
        sta pf_ptr
        lda cases+1
        sta pf_ptr+1
        jsr pf_set_font
        lda cases+2
        sta left
        lda #<(cases+3)
        sta p
        lda #>(cases+3)
        sta p+1

case:
.ifdef BOX
        jsr get
        jsr pf_set_mode
        ldx #0
:       jsr get                 ; x, y, width, height, spacing, style
        sta box,x
        inx
        cpx #9
        bne :-
        lda box+8
.else
        jsr get
        sta size
        jsr get
        sta width
        jsr get
        sta width+1
        jsr get
.endif
        sta style
        and #63
        jsr pf_set_style
        lda p
        sta text
        sta start
        lda p+1
        sta text+1
        sta start+1
skip:   jsr get                 ; to the next case
        bne skip

.ifdef BOX
        lda box
        sta pf_x
        lda box+1
        sta pf_x+1
        lda box+2
        sta pf_y
        lda box+3
        sta pf_y+1
        lda box+4
        sta pf_box_w
        lda box+5
        sta pf_box_w+1
        lda box+6
        sta pf_box_h
        lda box+7
        sta pf_box_step
        lda text
        sta pf_str
        lda text+1
        sta pf_str+1
        bit style
        bmi plain
        jsr pf_draw_box_styled
        jmp drawn
plain:  jsr pf_draw_box
drawn:  jsr offset
        lda pf_lines
        sta out+2
        lda #3
        ldx #0
        jsr write
        lda #<screen
        sta args
        lda #>screen
        sta args+1
        lda #<SIZE
        ldx #>SIZE
        jsr write_from
.else
again:  ldx size
        lda #$A5
        sta line,x
        lda #<line
        sta pf_ptr
        lda #>line
        sta pf_ptr+1
        lda width
        sta pf_x
        lda width+1
        sta pf_x+1
        lda text
        sta pf_str
        lda text+1
        sta pf_str+1
        lda size
        bit style
        bmi plain
        jsr pf_wrap_styled
        jmp wrapped
plain:  jsr pf_wrap
wrapped:
        sta text
        stx text+1
        jsr offset
        lda #2
        ldx #0
        jsr write
        lda #<line
        sta args
        lda #>line
        sta args+1
        ldx #$FF
:       inx
        lda line,x
        bne :-
        inx
        txa
        ldx #0
        jsr write_from
        ldx size
        lda line,x
        sta out
        lda #1
        ldx #0
        jsr write
        lda text+1
        bne again
.endif
        dec left
        beq :+
        jmp case
:       lda #0
        jmp exit

get:    ldy #0
        lda (p),y
        inc p
        bne :+
        inc p+1
:       cmp #0
        rts

offset: cpx #0                  ; A/X = the rest -> out[]
        bne :+
        lda #$FF
        sta out
        sta out+1
        rts
:       sec
        sbc start
        sta out
        txa
        sbc start+1
        sta out+1
        rts

write:  pha                     ; A/X bytes from out[]
        lda #<out
        sta args
        lda #>out
        sta args+1
        pla
write_from:
.ifndef NOOUT
        pha
        lda #<args
        sta c_sp
        lda #>args
        sta c_sp+1
        lda #1
        sta args+2
        lda #0
        sta args+3
        pla
        jsr _write
.endif
        rts

.bss
left:   .res 1
size:   .res 1
width:  .res 2
style:  .res 1
text:   .res 2
start:  .res 2
box:    .res 9
out:    .res 3
args:   .res 4
line:   .res 256
screen: .res SIZE
.rodata
.include "cases.inc"
