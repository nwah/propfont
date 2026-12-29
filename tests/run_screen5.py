#!/usr/bin/env python3
"""Draw random strings with the MSX2's SCREEN 5 library in openMSX and compare 64K of
VRAM (pages 0 and 1) with a plain model after every drawing; also check the width,
that register 14 is left at 0 and that the other set, IX and IY survive.
Usage: run_screen5.py [--tables=K] [seed]   (--tables: PF_TABLES, 4, 2 or 0)"""
import os, subprocess, sys
from multiprocessing import Pool
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
sys.path[:0] = [here, os.path.join(root, 'tools')]
import run
import run_msx as rm
rnd, SEED, out = run.rnd, run.SEED, run.out

DRIVER, LIB = here + '/screen5_driver.asm', root + '/src/z88dk/propfont.asm'
W, H, LINE, PAGE, VRAM = 256, 212, 128, 0x8000, 0x10000
BATCHES, CASES, FIRST_ON_PAGE_1 = 16, 30, 14
MODES = 'OR', 'COPY', 'INVERT', 'XOR', 'ERASE'
SENTINELS = 0x1234, 0x5678, 0x9ABC, 0xDEF0, 0x2468          # BC', DE', HL', IX, IY
DUMP = VRAM + 1 + 12            # VRAM, register 14, the driver's results

rm.H, rm.CASES, rm.BATCHES = H, CASES, BATCHES
rm.MACHINE = ['-machine', 'C-BIOS_MSX2', '-carta', 'test.rom']
rm.TCL = rm.TCL[:rm.TCL.index('debug set_bp %(case_done)d')] + '''
debug set_bp %(case_done)d {} {
    puts -nonewline $dump [debug read_block VRAM 0 65536]
    puts -nonewline $dump [binary format c [debug read {VDP regs} 14]]
    puts -nonewline $dump [debug read_block memory %(results)d 12]
}
debug set_bp %(all_done)d {} { set done 1; finish }
after realtime 60 { finish }
'''

def serialise(cases, font, base=rm.BASE, page=0):
    """cases.bin: font address, count, page, cases, then the font in column order.
    A case may have a ninth item, its colors; without, only its size is right."""
    word = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
    body = b''.join(bytes([c[0], c[8] if len(c) > 8 else 0]) + word(c[1]) + word(c[2]) +
                    bytes([c[3], c[4]]) + word(c[5]) + word(c[6]) + c[7] + b'\0' for c in cases)
    return word(base + 4 + len(body)) + bytes([len(cases), page]) + body + font

plain_cases = rm.make_cases

def make_cases(f):
    """run_msx's cases, many of them moved to where register 14 changes"""
    cases = plain_cases(f)
    for i in range(0, len(cases), 3):
        mode, l, r, t, b, x, y, text = cases[i]
        y = 128 - rnd.randrange(f['h'] + 1)
        t, b = (0, H) if rnd.random() < .5 else (rnd.randrange(128), rnd.randrange(129, H + 1))
        cases[i] = mode, l, r, t, b, x, y, text
    return cases

rm.serialise, rm.make_cases = serialise, make_cases

def make_batch(n):
    f, wide, cases, data = rm.make_batch(n)
    font = data[int.from_bytes(data[:2], 'little') - rm.BASE:]
    page = int(n >= FIRST_ON_PAGE_1)
    cases = [c + (rnd.randrange(256),) for c in cases]
    return f, wide, page, cases, serialise(cases, font, page=page)

def initial():
    def byte(a):
        n = (2 * (a & 255) + 5 * (a >> 8) + 3 * (a >> 7 & 1)) & 15
        return n << 4 | (n + 1) & 15
    return bytearray(byte(a) for a in range(VRAM))

def model(case, f, scr, page):
    """Draw one case into scr. run_msx's model, on two 1-bit planes, says which pixels
    are text (copy) and which are box but not text (invert)."""
    mode = case[0]; fg, bg = case[8] >> 4, case[8] & 15
    planes = []
    for plane_mode in 1, 2:             # PF_COPY, PF_INVERT
        plane = bytearray(32 * H)
        rm.model((plane_mode,) + case[1:8], f, plane, lambda px, py: py * 32 + (px >> 3))
        planes.append(plane)
    for i, (text, blank) in enumerate(zip(*planes)):
        if not text | blank: continue
        py, column = divmod(i, 32)
        for n in range(8):
            ink, paper = text & 0x80 >> n, blank & 0x80 >> n
            if not ink | paper: continue
            px = column * 8 + n
            a = page * PAGE + py * LINE + (px >> 1); shift = 0 if px & 1 else 4
            was = scr[a] >> shift & 15
            if mode == 0: new = fg if ink else was
            elif mode == 1: new = fg if ink else bg
            elif mode == 2: new = bg if ink else fg
            elif mode == 3: new = was ^ fg ^ bg if ink else was
            else: new = bg if ink else was
            scr[a] = scr[a] & ~(15 << shift) | new << shift

def assemble(d, data):
    """Build test.rom in d; return the addresses of the public labels."""
    os.makedirs(d, exist_ok=True)
    for old in 'app.bin', 'app.map', 'test.rom', 'vram.bin', 'fast.txt':
        if os.path.exists(f'{d}/{old}'): os.remove(f'{d}/{old}')
    open(d + '/cases.bin', 'wb').write(data)
    asm = lambda *a: subprocess.run(['z88dk-z80asm', '-b', '-O.', *a], cwd=d, check=True)
    asm('-m', '-r=0xD400', '-D__MSX__', '-DPF_SCREEN5', '-DPF_TABLES=' + run.TABLES,
        f'-I{root}/src/z88dk', '-o=app.bin', DRIVER, LIB)
    asm('-r=0x4000', '-DCASES', '-I.', '-o=test.rom', rm.ROM)
    if 0xD400 + os.path.getsize(d + '/app.bin') > 0xE800:
        raise RuntimeError(f'{d}/app.bin runs into PF_COLORS')
    rom = open(d + '/test.rom', 'rb').read()
    if len(rom) != 0x4000 or rom[rm.BASE - 0x4000:][:len(data)] != data:
        raise RuntimeError(f'{d}/test.rom: want 16K with cases.bin at ${rm.BASE:04X}')
    text = open(d + '/app.map').read()
    return {k: int(v, 16) for k, v in rm.re.findall(r'^(\w+)\s*=\s*\$([0-9A-F]+)', text, rm.re.M)}

def pixels(got, want):
    """Describe where two 64K dumps differ"""
    where = []
    for a in (a for a in range(VRAM) if got[a] != want[a]):
        page, py, column = a // PAGE, a % PAGE // LINE, a % LINE
        for n in 0, 1:
            shift = 0 if n else 4
            g, w = got[a] >> shift & 15, want[a] >> shift & 15
            if g != w: where.append((page, column * 2 + n, py, g, w))
    spots = ', '.join(f'page {p} x={x} y={y} is {g} want {w}' for p, x, y, g, w in where[:4])
    xs, ys = [p[1] for p in where], sorted({(p[0], p[2]) for p in where})
    return f'{len(where)} pixels differ, x {min(xs)}-{max(xs)}, (page, y) {ys[:6]}: {spots}'

def check(cases, f, page, dumps):
    """Return [(case number, what differs)]. Carries on from the actual VRAM."""
    scr, bad = initial(), []
    for i, case in enumerate(cases):
        got = dumps[i * DUMP:(i + 1) * DUMP]
        if len(got) != DUMP:
            bad.append((i, 'no dump')); continue
        model(case, f, scr, page)
        what = []
        if got[:VRAM] != scr:
            what.append(pixels(got[:VRAM], scr))
            scr = bytearray(got[:VRAM])
        if got[VRAM]: what.append(f'register 14 is {got[VRAM]}')
        words = [int.from_bytes(got[VRAM + 1 + k:VRAM + 3 + k], 'little') for k in range(0, 12, 2)]
        width = rm.width(case[:8], f)
        if words[0] != width: what.append(f'width {words[0]}, want {width}')
        for name, g, w in zip(("BC'", "DE'", "HL'", 'IX', 'IY'), words[1:], SENTINELS):
            if g != w: what.append(f'{name} is ${g:04X}, want ${w:04X}')
        if what: bad.append((i, '; '.join(what)))
    return bad

def describe(n, i, case, f, wide):
    mode, l, r, t, b, x, y, text, color = case
    return (f'batch {n} case {i}: mode,l,r,t,b,x,y={(MODES[mode], l, r, t, b, x, y)} '
            f'color ${color:02X}, {len(text)} chars, height {f["h"]} wide {wide}')

def batch(n):
    f, wide, page, cases, data = make_batch(n)
    d = os.path.join(out, f'screen5-{n}')
    dumps, fast, where, done = rm.emulate(d, assemble(d, data))
    bad = check(cases, f, page, dumps)
    lines = [f'FAIL {describe(n, i, cases[i], f, wide)}: {what}' for i, what in bad[:3]]
    if fast: lines.append(f'batch {n}: {fast} too-fast accesses, first at {" ".join(where)}')
    if not done: lines.append(f'batch {n}: all_done not reached (see {d}/openmsx.log)')
    return len(cases), len(bad), fast, done, lines

def main():
    with Pool(4) as pool: results = pool.map(batch, range(BATCHES))
    for r in results:
        for line in r[4]: print(line)
    n, bad, fast = (sum(r[i] for r in results) for i in range(3))
    print(f'{n - bad} of {n} random drawings match the model')
    print(f'{fast} too-fast VRAM accesses', flush=True)
    sys.exit(bool(bad or fast or not all(r[3] for r in results)))

if __name__ == '__main__': main()
