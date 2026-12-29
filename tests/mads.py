"""The MADS version of the library, for the tests of the cc65 one: assembled at a fixed address,
with an object file that gives its addresses to the ca65 drivers.
MADS is mads on PATH, or what the environment variable MADS says."""
import os, subprocess
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE, BSS, DRIVER = 0x0200, 0x1400, 0x2700
FILES = 'propfont', 'pf_charset', 'pf_style', 'pf_wrap', 'pf_box'
ZERO_PAGE = 'pf_ptr', 'pf_str', 'pf_x', 'pf_y'
CONFIG = f'''SYMBOLS {{ __EXEHDR__: type = import; }}
MEMORY {{
    ZP:     file = "", start = $0000, size = $0080;
    HEADER: file = %O, start = $0000, size = $000C;
    MAIN:   file = %O, start = ${CODE:04X}, size = ${DRIVER - CODE:04X}, define = yes, fill = yes, fillval = $A5;
    DRIVER: file = %O, start = ${DRIVER:04X}, size = ${0xFF00 - DRIVER:04X};
}}
SEGMENTS {{
    ZEROPAGE: load = ZP,     type = zp;
    EXEHDR:   load = HEADER, type = ro;
    MADS:     load = MAIN,   type = rw;
    STARTUP:  load = DRIVER, type = ro;
    CODE:     load = DRIVER, type = ro;
    RODATA:   load = DRIVER, type = ro;
    DATA:     load = DRIVER, type = rw, optional = yes;
    BSS:      load = DRIVER, type = bss, define = yes;
}}
'''

def library(d, tables='4'):
    """Assemble it in directory d; return what cl65 needs to link with it"""
    with open(d + '/library.asm', 'w') as f:
        f.write(f' opt h-\nPF_BSS = {BSS}\nPF_TABLES = {tables}\n org {CODE}\n' +
                ''.join(f" icl '{name}.asm'\n" for name in FILES) +
                f' ert *>{BSS}\n ert ?pf_bss>{DRIVER}\n')
    done = subprocess.run([os.environ.get('MADS', 'mads'), 'library.asm', f'-i:{root}/src/mads',
                           '-o:library.bin', '-t:library.lab'], cwd=d, capture_output=True, text=True)
    if done.returncode: raise SystemExit(done.stdout + done.stderr)
    s = ['.segment "MADS"', f'.incbin "{d}/library.bin"']
    for line in open(d + '/library.lab'):
        bank, value, name = (line.split() + [''] * 3)[:3]
        name = name.lower()
        if name.startswith('pf_') and '.' not in name:
            s.append(f".export{'zp' if name in ZERO_PAGE else ''} {name} = ${value}")
    open(d + '/library.s', 'w').write('\n'.join(s) + '\n')
    open(d + '/library.cfg', 'w').write(CONFIG)
    return ['-C', d + '/library.cfg', d + '/library.s']
