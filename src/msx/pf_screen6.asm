; SCREEN 6 in a library with more screens
    INCLUDE "../msx/driver.inc"
    PUBLIC pf_i_screen6
    defc pf_i_screen6 = driver
    defc SCREEN = 6
    defc WIDTH  = 512
    defc HEIGHT = 212
    INCLUDE "../msx/screen567.inc"
leave:
    xor a                           ; as the BIOS expects it
    jp set_bank
    INCLUDE "../msx/driver_end.inc"
