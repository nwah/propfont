; SCREEN 5 in a library with more screens
    INCLUDE "../msx/driver.inc"
    PUBLIC pf_i_screen5
    defc pf_i_screen5 = driver
    defc SCREEN = 5
    defc WIDTH  = 256
    defc HEIGHT = 212
    INCLUDE "../msx/screen567.inc"
leave:
    xor a                           ; as the BIOS expects it
    jp set_bank
    INCLUDE "../msx/driver_end.inc"
