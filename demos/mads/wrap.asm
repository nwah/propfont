; Wrapped and styled text, with the ROM's characters: an italic paragraph in lines centered one
; by one, and a longer text that goes on from one box to the next. As demos/atari/wrap.c:
; mads wrap.asm -i:../../src/mads -o:wrap.xex

SPACING = 10
LINE_SIZE = 64

        .zpvar = $E0            ; propfont has $80-$D5
        .zpvar rest y0 .word

        org $2000

start   ldx #$60                ; GRAPHICS 8+16
        mva #12 $342,x          ; close
        jsr $E456
        ldx #$60
        mva #3 $342,x           ; open
        mwa #sname $344,x
        mva #12 $34A,x
        mva #8 $34B,x
        jsr $E456
        mva #14 709             ; white on black
        mva #0 710

        mwa #font pf_ptr
        mwa #$E000 pf_str
        jsr pf_from_charset
        mwa $58 pf_ptr
        jsr pf_init
        mwa #font pf_ptr
        jsr pf_set_font

; line by line
        lda #PF_ITALIC
        jsr pf_set_style
        mwa #quote rest
        mwa #8 y0
next    mwa rest pf_str
        mwa #line pf_ptr
        mwa #260 pf_x
        lda #LINE_SIZE
        jsr pf_wrap_styled
        sta rest
        stx rest+1
        cpx #0                  ; nothing was left
        beq boxes
        mwa #line pf_str
        jsr pf_styled_width     ; x = (320 - width) / 2
        sta pf_x
        stx pf_x+1
        sec
        lda #<PF_SCREEN_WIDTH
        sbc pf_x
        sta pf_x
        lda #>PF_SCREEN_WIDTH
        sbc pf_x+1
        lsr @
        sta pf_x+1
        ror pf_x
        mwa y0 pf_y
        mwa #line pf_str
        jsr pf_draw_styled
        adw y0 #SPACING
        jmp next

; two columns: the second goes on where the first is full
boxes   mwa #story pf_str
        mwa #8 pf_x
        jsr box
        cpx #0                  ; all of it is drawn
        beq stop
        sta pf_str
        stx pf_str+1
        mwa #168 pf_x
        jsr box
stop    jmp stop

box     mwa #50 pf_y
        mwa #144 pf_box_w
        mva #100 pf_box_h
        mva #SPACING pf_box_step
        jmp pf_draw_box

sname   .by 'S:' $9B
quote   .by 'It was the best of times, it was the worst of times, it was the age of wisdom, '
        .by 'it was the age of foolishness' 0
story   .by 'Call me Ishmael. Some years ago - never mind how long precisely - having little or no '
        .by 'money in my purse, and nothing particular to interest me on shore, I thought I would '
        .by 'sail about a little and see the watery part of the world.' PF_NEWLINE PF_NEWLINE
        .by 'It is a way I have of driving off the spleen and regulating the circulation.' 0

        icl 'propfont.asm'
        icl 'pf_charset.asm'
        icl 'pf_style.asm'
        icl 'pf_wrap.asm'
        icl 'pf_box.asm'
font    .ds PF_CHARSET_SIZE
line    .ds LINE_SIZE

        run start
