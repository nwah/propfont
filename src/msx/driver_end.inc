; The end of a screen's module: its table for screens.inc. The module has WIDTH and HEIGHT
cell1:
    CELL1
    ret
cell2:
    CELL2
    ret
cell3:
    CELL3
    ret
next_column:
    NEXT_COLUMN
    ret
skip_column:
    SKIP_COLUMN
    ret
driver:
    defw place, read_strip, write_strip, leave, set_page, set_up, set_colors
    defw cell1, cell2, cell3, next_column, skip_column, strips
    defb DIRECT_FROM, DIRECT_MODES, HEIGHT
    defw WIDTH
