; The MSX's part of ../z88dk/demo.asm: SCREEN 2, through the BIOS.
    defc WRTVRM = $004D
    defc FILVRM = $0056
    defc INIGRP = $0072
    defc CHGCPU = $0180             ; turboR only
    defc FORCLR = $F3E9
    defc FRAMES = $FC9E             ; JIFFY

demo_screen:
    ld a,($002D)                    ; MSX version: 3 is a turboR
    cp 3
    ld a,$81                        ; R800, with its LED on
    call nc,CHGCPU
    ld hl,$010F                     ; white on black
    ld (FORCLR),hl
    ld a,1
    ld (FORCLR+2),a
    call INIGRP
    ld hl,$2000
    ld bc,$1800
    ld a,$F1
    jp FILVRM

demo_clear:
    ld hl,PF_SCREEN
    ld bc,$1800
    xor a
    jp FILVRM

demo_poke:
    push bc
    ld e,a
    ld a,c
    rrca
    rrca
    rrca
    and 31
    ld h,a
    ld a,32
    sub b
    add a,a
    add a,a
    add a,a
    ld l,a
    ld a,c
    and 7
    or l
    ld l,a
    ld a,e
    call WRTVRM
    pop bc
    ret

demo_hz:
    ld a,($002B)                    ; bit 7: 50 Hz
    rlca
    ld a,6
    ret nc
    dec a
    ret

title:    defm "  propfont: proportional text for the MSX"
