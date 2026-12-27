; Make a proportional font from a 1K Atari character set.
;
; pf_from_charset makes characters 32-127. pf_from_intl_charset makes 1-128, for
; the international character set: its a acute is code 0, which ends a string, so
; the font has it as 128 (0 in inverse video).

.include "propfont.inc"
.include "charset8.inc"

.code
pf_from_intl_charset:
        ldx #7
        jmp make
pf_from_charset:
        ldx #3
        jmp make

locate: and #$7F                ; its place in the set: 0-31 are at 64, 32-95 at 0,
        cmp #96                 ; 96-127 at 96
        bcs :+
        adc #64
        cmp #96
        bcc :+
        sbc #96
:       ldy #0
        sty src+1
        asl a
        rol src+1
        asl a
        rol src+1
        asl a
        rol src+1
        clc
        adc pf_str
        sta src
        lda src+1
        adc pf_str+1
        sta src+1
        clc
        rts

.rodata
headers: .byte 8, 32, 96, 7
        .byte 8, 1, 128, 7
