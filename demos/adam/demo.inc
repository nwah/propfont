; The Coleco Adam's part of ../z88dk/demo.asm. z88dk has set up the graphics mode.
    EXTERN FILVRM, nmi_vectors, l_tms9918_disable_interrupts, l_tms9918_enable_interrupts

demo_screen:
    ld hl,demo_frame
    ld (nmi_vectors),hl
    call l_tms9918_disable_interrupts
    ld a,1                          ; a black border
    out ($BF),a
    ld a,$87
    out ($BF),a
    call l_tms9918_enable_interrupts
    ld hl,$2000                     ; white on black
    ld bc,$1800
    ld a,$F1
    jp FILVRM

demo_frame:
    ld hl,(FRAMES)
    inc hl
    ld (FRAMES),hl
    ret

demo_clear:
    ld hl,PF_SCREEN
    ld bc,$1800
    xor a
    jp FILVRM

demo_poke:
    push bc
    push af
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
    ld a,c
    rrca
    rrca
    rrca
    and 31
    ld h,a
    pop af
    ld bc,1
    call FILVRM
    pop bc
    ret

demo_hz:                            ; NTSC only
    ld a,6
    ret

FRAMES:   defw 0
title:    defm "  propfont: proportional text for the Coleco Adam"
