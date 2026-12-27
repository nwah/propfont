; Makes both kinds of font from charset.bin in z88dk-ticks (see run_msx.py), then ends at 0.
    INCLUDE "propfont.inc"
start:
    ld sp,$FFF0
    ld a,$55                        ; to see where the fonts end
    ld ($C000+PF_CHARSET_SIZE),a
    ld ($D000+PF_FULL_CHARSET_SIZE),a
    ld hl,charset+32*8
    ld de,$C000
    call pf_from_charset
    ld hl,charset
    ld de,$D000
    call pf_from_full_charset
    jp 0
charset:
    INCBIN "charset.bin"
