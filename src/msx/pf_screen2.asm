; SCREEN 2 and 4 in a library with more screens
    INCLUDE "../msx/driver.inc"
    PUBLIC pf_i_screen2
    defc pf_i_screen2 = driver
    defc WIDTH  = 256
    defc HEIGHT = 192
    INCLUDE "../msx/screen.inc"
    defc set_page = pf_set_screen
leave:
set_up:
set_colors:                         ; they are in the color table, which is the program's
    ret
    INCLUDE "../msx/driver_end.inc"
