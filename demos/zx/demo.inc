; The ZX Spectrum's part of ../z88dk/demo.asm.
    defc FRAMES = $5C78

demo_screen:
    xor a                           ; white on black
    out ($FE),a
    ld hl,$5800
    ld de,$5801
    ld bc,$02FF
    ld (hl),$07
    ldir
    ; fall into demo_clear

demo_clear:
    ld hl,PF_SCREEN
    ld de,PF_SCREEN+1
    ld bc,$17FF
    ld (hl),0
    ldir
    ret

demo_poke:
    ld e,a
    ld a,c
    rrca
    rrca
    rrca
    and $18
    ld h,a
    ld a,c
    and 7
    or h
    or PF_SCREEN/256
    ld h,a
    ld a,c
    add a,a
    add a,a
    and $E0
    add a,32                        ; may wrap: 32-B more
    sub b
    ld l,a
    ld (hl),e
    ret

demo_hz:
    ld a,5
    ret

title:    defm "  propfont: proportional text for the ZX Spectrum"
