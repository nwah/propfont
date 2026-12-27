; Makes both kinds of font from the character set in charset.inc under sim65 and
; writes them out.
.include "propfont.inc"
.import exit
.importzp c_sp
.export startup
_write = $FFF7
SIZE = PF_CHARSET_SIZE + PF_INTL_CHARSET_SIZE

.macro MAKE routine, buffer
        lda #<(buffer)
        sta pf_ptr
        lda #>(buffer)
        sta pf_ptr+1
        lda #<charset
        sta pf_str
        lda #>charset
        sta pf_str+1
        jsr routine
.endmacro

.segment "STARTUP"
startup:
        cld
        ldx #$FF
        txs
        MAKE pf_from_charset, fonts
        MAKE pf_from_intl_charset, fonts+PF_CHARSET_SIZE
        lda #<args
        sta c_sp
        lda #>args
        sta c_sp+1
        lda #<SIZE
        ldx #>SIZE
        jsr _write
        lda #0
        jmp exit

.data
args:   .addr fonts             ; for write: buffer, file 1
        .word 1
.bss
fonts:  .res SIZE
.rodata
charset:
.include "charset.inc"
