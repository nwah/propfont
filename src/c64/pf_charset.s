; Make a proportional font from a C64 character set with lowercase, in screen code order:
; the ROM's is at $D800. The font is in PETSCII, from $A4 round to $5E: that has every
; character cc65 puts in a string. Control codes get no width.

.include "propfont.inc"
.include "charset8.inc"

PORT  = $01                     ; the 6510's: bit 2 clear puts the character ROM at $D000

.bss
cell:   .res 8

.code
pf_from_charset:
        ldx #3
        jmp make

; Copy the character to cell, as the ROM can't stay in place of the I/O.
locate: ldx #7                  ; screen codes:
        cmp #$20
        bcc none
        cmp #$40
        bcc found               ; $20-$3F are the same
        cmp #$60
        bcc low                 ; $40-$5F are 0-31
        cmp #$C0
        bcc graphics
        cmp #$FF
        beq pi
        and #$7F                ; $C0-$FE are $40-$7E. Carry is still clear
        bcc found
graphics:
        eor #$C0                ; $A4-$BF are $64-$7F
        bne found
pi:     lda #$5E
        bne found
low:    and #$1F
found:  ldy #0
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
        ldy #7
        and #$F0
        cmp #$D0
        beq rom
@copy:  lda (src),y
        sta cell,y
        dey
        bpl @copy
copied: clc
at_cell:
        lda #<cell
        sta src
        lda #>cell
        sta src+1
        rts

rom:    php
        sei                     ; interrupt handlers need the I/O
        lda PORT
        pha
        and #$FB
        sta PORT
@copy:  lda (src),y
        sta cell,y
        dey
        bpl @copy
        pla
        sta PORT
        plp
        jmp copied

none:   lda #0
@clear: sta cell,x
        dex
        bpl @clear
        sec
        jmp at_cell

.rodata
headers: .byte 8, $A4, 187, 7
