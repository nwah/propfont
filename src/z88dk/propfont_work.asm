; The library's work RAM, for programs that don't define PF_WORK themselves.
    INCLUDE "pf_tables.inc"
    PUBLIC PF_WORK
    SECTION bss_user
buffer:
    defs (TABLE_PAGES+4+COLOR_PAGES)*256+255
    defc PF_WORK = (buffer+255)/256*256
