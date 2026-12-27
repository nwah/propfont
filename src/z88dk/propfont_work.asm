; The library's work RAM, for programs that don't define PF_WORK themselves.
    PUBLIC PF_WORK
    SECTION bss_user
buffer:
    defs 5*1024+255
    defc PF_WORK = (buffer+255)/256*256
