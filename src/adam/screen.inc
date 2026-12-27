; The Coleco Adam's 256x192 graphics, for ../z88dk/propfont.asm: the same VDP as the
; MSX's, but its interrupt is the NMI, which can't be held off. z88dk's handler doesn't
; read the VDP's status while __vdp_enable_status has bit 7 set; it is read here after
; each strip instead, so the next interrupt comes on time.

    EXTERN __vdp_enable_status
    defc DATA  = $BE                ; VDP ports
    defc CTRL  = $BF

MACRO ADDRESS_BEGIN
ENDM
MACRO ADDRESS_END
ENDM
MACRO ACCESS_BEGIN
    ld a,$80
    ld (__vdp_enable_status),a
ENDM
MACRO ACCESS_END
    xor a
    ld (__vdp_enable_status),a
    in a,(CTRL)
ENDM
MACRO BYTE_DELAY
    nop
ENDM

    INCLUDE "screen2.inc"
