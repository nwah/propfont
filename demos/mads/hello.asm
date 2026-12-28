; The smallest propfont program for MADS, with the ROM's characters:
; mads hello.asm -i:../../src/mads -o:hello.xex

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

        mwa #font pf_ptr        ; a font from the ROM's characters
        mwa #$E000 pf_str
        jsr pf_from_charset
        mwa $58 pf_ptr          ; the screen
        jsr pf_init
        mwa #font pf_ptr
        jsr pf_set_font

        mwa #20 pf_x
        mwa #92 pf_y
        mwa #text pf_str
        jsr pf_draw
        jmp *

sname   .by 'S:' $9B
text    .by 'Hello from MADS!' 0

        icl 'propfont.asm'
        icl 'pf_charset.asm'
font    .ds PF_CHARSET_SIZE

        run start
