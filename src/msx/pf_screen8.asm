; SCREEN 8 in a library with more screens
    INCLUDE "../msx/driver.inc"
    PUBLIC pf_i_screen8
    defc pf_i_screen8 = driver
    defc SCREEN = 8
    defc WIDTH  = 256
    defc HEIGHT = 212
    INCLUDE "../msx/screen8.inc"
leave:
    xor a                           ; as the BIOS expects it
    jp set_bank
    INCLUDE "../msx/driver_end.inc"
