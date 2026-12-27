; As msx_driver.asm, for the Coleco Adam (see run_adam.py). Loaded at 0. The NMI
; handler treats the VDP as z88dk's does.
    INCLUDE "propfont.inc"
IFDEF STYLED                        ; the style is in the mode's high 5 bits
    INCLUDE "pf_style.inc"
ENDIF
    PUBLIC PF_WORK, case_done, all_done, measured, __vdp_enable_status
    defc PF_WORK = $C000
    di
    ld sp,$F000
    jp start
    defs $66-ASMPC
nmi:
    push af
    ld a,(__vdp_enable_status)
    rlca
    jr c,nmi_done
    in a,($BF)
nmi_done:
    pop af
    retn
__vdp_enable_status:
    defb 0

registers:                          ; SCREEN 2, interrupts off
    defb $02,$80, $C0,$81, $06,$82, $FF,$83, $03,$84, $36,$85, $07,$86, $01,$87
start:
    in a,($BF)
    ld hl,registers
    ld bc,16*256+$BF
    otir
                                    ; a pattern: a*37 + (a>>8)*11 + 5
    xor a
    out ($BF),a
    ld a,$40
    out ($BF),a
    ld hl,0
    ld c,5
fill:
    ld a,c
    out ($BE),a
    add a,37
    ld c,a
    inc l
    jr nz,fill
    ld a,c                          ; 256*37 is 0 mod 256
    add a,11
    ld c,a
    inc h
    ld a,h
    cp 24
    jr nz,fill
    ld a,$E0                        ; interrupts on, all through the test
    out ($BF),a
    ld a,$81
    out ($BF),a
    ld hl,PF_SCREEN
    call pf_init
    ld hl,($6000)
    call pf_set_font
    ld a,($6002)
    ld b,a
    ld hl,$6003
case:
    push bc
    ld a,(hl)
    inc hl
    push hl
IFDEF STYLED
    ld c,a
    rrca
    rrca
    rrca
    and 31
    call pf_set_style
    ld a,c
    and 7
ENDIF
    call pf_set_mode
    pop hl
    ld de,pf_clip_l
    ld bc,4
    ldir
    ld de,pf_clip_t
    ldi
    ldi
    push hl
    call pf_set_clip
    pop hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)
    inc hl
    push hl
IFDEF STYLED
    call pf_draw_styled
ELSE
    call pf_draw
ENDIF
    pop hl
    push hl
IFDEF STYLED
    call pf_styled_width
ELSE
    call pf_text_width
ENDIF
    ld (measured),hl
    pop hl
case_done:
    ld a,(hl)
    inc hl
    or a
    jr nz,case_done_skip
    pop bc
    djnz case
all_done:
    jr all_done
case_done_skip:
    ld a,(hl)
    inc hl
    or a
    jr nz,case_done_skip
    pop bc
    djnz case
    jr all_done
measured:
    defw 0
