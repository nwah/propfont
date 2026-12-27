; The MSX's SCREEN 2, for ../z88dk/propfont.asm

    defc DATA  = $98                ; VDP ports
    defc CTRL  = $99

MACRO ADDRESS_BEGIN
    di
ENDM
MACRO ADDRESS_END
    ei
ENDM
MACRO ACCESS_BEGIN
ENDM
MACRO ACCESS_END
ENDM
MACRO BYTE_DELAY                    ; its loop takes 29 T-states, with the MSX's wait states
ENDM

    INCLUDE "screen2.inc"
