; 16K cartridge that copies a program to RAM at $D400 and runs it.
    org $4000
    defm "AB"
    defw boot
    defs 12
boot:
    di
    ld sp,$F380
    ld hl,app
    ld de,$D400
    ld bc,app_end-app
    ldir
    ei
    jp $D400
app:
    INCBIN "app.bin"
app_end:
IFDEF CASES
    defs $2000-ASMPC             ; to $6000 (ASMPC counts from 0 here)
    INCBIN "cases.bin"
ENDIF
    defs $4000-ASMPC,$FF
