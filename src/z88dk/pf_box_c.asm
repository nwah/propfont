; C bindings for sccz80 and zsdcc, see pf_wrap.h

    INCLUDE "propfont.inc"
    INCLUDE "pf_wrap.inc"
    PUBLIC _pf_draw_box, _pf_lines, pf_i_box_args
    defc _pf_lines = pf_lines

_pf_draw_box:
    call pf_i_box_args
    jp pf_draw_box

pf_i_box_args:                      ; take the arguments off the stack -> the parameters
    pop hl
    ld (back+1),hl
    pop hl                          ; the binding's own return address
    ld (home+1),hl
    pop hl                          ; text
    pop bc
    ld a,c
    ld (pf_box_step),a
    pop bc
    ld a,c
    ld (pf_box_h),a
    pop bc
    ld (pf_box_w),bc
    pop bc                          ; y
    pop de                          ; x
    push hl
home:
    ld hl,0
    ex (sp),hl
back:
    jp 0
