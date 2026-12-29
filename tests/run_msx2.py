#!/usr/bin/env python3
"""Draw random strings with the MSX2's SCREEN 5 library in openMSX and compare all 128K of
VRAM (pages 0-3) with a plain model after every drawing; also check the width, that register
14 is left at 0 and that the other set, IX and IY survive. Some batches change the page with
pf_set_screen between drawings, and then often keep the colors, mode, style and clip.
Then drawings of the styled text of pf_style.
Usage: run_screen5.py [--styled] [--tables=K] [seed]
(--styled: only the styled drawings; --tables: PF_TABLES, 4, 2 or 0)"""
import contextlib, os, subprocess, sys
from multiprocessing import Pool
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
sys.path[:0] = [here, os.path.join(root, 'tools')]
import run
import run_msx as rm
rnd, SEED, out = run.rnd, run.SEED, run.out

DRIVER, LIB = here + '/screen5_driver.asm', root + '/src/z88dk/propfont.asm'
W, H, LINE, PAGE, VRAM = 256, 212, 128, 0x8000, 0x20000
BATCHES, STYLED_BATCHES, CASES = 16, 8, 30
# The page of each batch; None: a page for every drawing, set with pf_set_screen
PAGES = [0] * 8 + [1, 1, 2, 2, 3, 3, None, None]
STYLED_PAGES = [0, 0, 1, 2, 3, 3, None, None]
SET_SCREEN, KEEP = 1, 2                             # a case's flags
MODES = 'OR', 'COPY', 'INVERT', 'XOR', 'ERASE'
SENTINELS = 0x1234, 0x5678, 0x9ABC, 0xDEF0, 0x2468          # BC', DE', HL', IX, IY
RESULTS = 12                    # the driver's bytes of results after VRAM and register 14

# 'length' is how many bytes of results there are at 'results'
TCL = rm.TCL[:rm.TCL.index('debug set_bp %(case_done)d')] + '''
debug set_bp %(case_done)d {} {
    puts -nonewline $dump [debug read_block VRAM 0 131072]
    puts -nonewline $dump [binary format c [debug read {VDP regs} 14]]
    puts -nonewline $dump [debug read_block memory %(results)d %(length)d]
}
debug set_bp %(all_done)d {} { set done 1; finish }
after realtime 60 { finish }
'''

def serialise(cases, font, base=rm.BASE, page=0):
    """cases.bin: font address, count, pf_init's page, cases, then the font in column order.
    A case is (mode and style, l, r, t, b, x, y, text, colors, page, flags); without the
    last three, only its size is right."""
    word = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
    body = b''
    for case in cases:
        mode, l, r, t, b, x, y, text = case[:8]
        colors, own, flags = case[8:] if len(case) > 8 else (0, 0, 0)
        body += (bytes([flags, own, mode & 7, mode >> 3, colors]) + word(l) + word(r) +
                 bytes([t, b]) + word(x) + word(y) + text + b'\0')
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

@contextlib.contextmanager
def screen5():
    """run_msx set up for SCREEN 5, for as long as this lasts"""
    ours = dict(H=H, CASES=CASES, BATCHES=BATCHES, STYLED_BATCHES=STYLED_BATCHES, TCL=TCL,
                MACHINE=['-machine', 'C-BIOS_MSX2', '-carta', 'test.rom'],
                serialise=serialise, make_cases=make_cases)
    theirs = {name: getattr(rm, name) for name in ours}
    vars(rm).update(ours)
    try: yield
    finally: vars(rm).update(theirs)

def make_batch(n, styling=False):
    """Return font, wide, cases and cases.bin"""
    with screen5():
        f, wide, plain, data = rm.make_batch(n, styling=styling)
    font = data[int.from_bytes(data[:2], 'little') - rm.BASE:]
    fixed = (STYLED_PAGES if styling else PAGES)[n]
    first = rnd.randrange(4) if fixed is None else fixed
    cases = []
    for i, case in enumerate(plain):
        colors, page, flags = rnd.randrange(256), first, 0
        if fixed is None:
            page, flags = rnd.randrange(4), SET_SCREEN
            if i and rnd.random() < .5:             # as the one before, but for the page
                flags |= KEEP
                before = cases[-1]
                case, colors = before[:5] + case[5:], before[8]
        cases.append(case + (colors, page, flags))
    return f, wide, cases, serialise(cases, font, page=first)

def initial():
    def byte(a):
        n = (2 * (a & 255) + 5 * (a >> 8 & 255) + 3 * (a >> 7 & 1) + 7 * (a >> 16)) & 15
        return n << 4 | (n + 1) & 15
    return bytearray(byte(a) for a in range(VRAM))

def model(case, f, scr):
    """Draw one case into scr. run_msx's model, on two 1-bit planes, says which pixels
    are text (copy) and which are box but not text (invert)."""
    mode = case[0] & 7; fg, bg = case[8] >> 4, case[8] & 15; page = case[9]
    planes = []
    for plane_mode in 1, 2:             # PF_COPY, PF_INVERT
        plane = bytearray(32 * H)
        rm.model((case[0] & ~7 | plane_mode,) + case[1:8], f, plane,
                 lambda px, py: py * 32 + (px >> 3))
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

def assemble(d, data, styling=False):
    """Build test.rom in d; return the addresses of the public labels."""
    os.makedirs(d, exist_ok=True)
    for old in 'app.bin', 'app.map', 'test.rom', 'vram.bin', 'fast.txt':
        if os.path.exists(f'{d}/{old}'): os.remove(f'{d}/{old}')
    open(d + '/cases.bin', 'wb').write(data)
    asm = lambda *a: subprocess.run(['z88dk-z80asm', '-b', '-O.', *a], cwd=d, check=True)
    extra = ['-DSTYLED', rm.STYLE_LIB] if styling else []
    asm('-m', '-r=0xD400', '-D__MSX__', '-DPF_SCREEN5', '-DPF_TABLES=' + run.TABLES,
        f'-I{root}/src/z88dk', '-o=app.bin', DRIVER, LIB, *extra)
    asm('-r=0x4000', '-DCASES', '-I.', '-o=test.rom', rm.ROM)
    if 0xD400 + os.path.getsize(d + '/app.bin') > 0xF000:
        raise RuntimeError(f'{d}/app.bin runs into the stack')
    rom = open(d + '/test.rom', 'rb').read()
    if len(rom) != 0x4000 or rom[rm.BASE - 0x4000:][:len(data)] != data:
        raise RuntimeError(f'{d}/test.rom: want 16K with cases.bin at ${rm.BASE:04X}')
    text = open(d + '/app.map').read()
    labels = {k: int(v, 16) for k, v in rm.re.findall(r'^(\w+)\s*=\s*\$([0-9A-F]+)', text, rm.re.M)}
    return dict(labels, length=RESULTS)

def pixels(got, want):
    """Describe where two dumps of VRAM differ"""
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

def check(cases, f, dumps, registers=True):
    """Return [(case number, what differs)]. Carries on from the actual VRAM. The driver's
    results are the width and, with registers, BC', DE', HL', IX and IY after pf_draw."""
    size = VRAM + 1 + (RESULTS if registers else 2)
    scr, bad = initial(), []
    for i, case in enumerate(cases):
        got = dumps[i * size:(i + 1) * size]
        if len(got) != size:
            bad.append((i, 'no dump')); continue
        model(case, f, scr)
        what = []
        if got[:VRAM] != scr:
            what.append(pixels(got[:VRAM], scr))
            scr = bytearray(got[:VRAM])
        if got[VRAM]: what.append(f'register 14 is {got[VRAM]}')
        words = [int.from_bytes(got[k:k + 2], 'little') for k in range(VRAM + 1, size, 2)]
        width = rm.width(case[:8], f)
        if words[0] != width: what.append(f'width {words[0]}, want {width}')
        for name, g, w in zip(("BC'", "DE'", "HL'", 'IX', 'IY'), words[1:], SENTINELS):
            if g != w: what.append(f'{name} is ${g:04X}, want ${w:04X}')
        if what: bad.append((i, '; '.join(what)))
    return bad

def describe(n, i, case, f, wide):
    mode, l, r, t, b, x, y, text, color, page, flags = case
    return (f'batch {n} case {i}: mode,l,r,t,b,x,y={(MODES[mode & 7], l, r, t, b, x, y)} '
            f'style {mode >> 3} color ${color:02X} page {page} flags {flags}, {len(text)} chars, '
            f'height {f["h"]} wide {wide}')

def batch(n, styling=False):
    f, wide, cases, data = make_batch(n, styling)
    d = os.path.join(out, f'screen5-s{n}' if styling else f'screen5-{n}')
    with screen5():
        dumps, fast, where, done = rm.emulate(d, assemble(d, data, styling))
    if styling: n = f's{n}'
    bad = check(cases, f, dumps)
    lines = [f'FAIL {describe(n, i, cases[i], f, wide)}: {what}' for i, what in bad[:3]]
    if fast: lines.append(f'batch {n}: {fast} too-fast accesses, first at {" ".join(where)}')
    if not done: lines.append(f'batch {n}: all_done not reached (see {d}/openmsx.log)')
    return len(cases), len(bad), fast, done, lines

def drawings(styling, batches):
    """Run the batches and report; return True if all is well."""
    with Pool(4) as pool: results = pool.starmap(batch, [(n, styling) for n in range(batches)])
    for r in results:
        for line in r[4]: print(line)
    n, bad, fast = (sum(r[i] for r in results) for i in range(3))
    print(f"{n - bad} of {n} {'styled' if styling else 'random'} drawings match the model")
    print(f'{fast} too-fast VRAM accesses', flush=True)
    return not bad and not fast and all(r[3] for r in results)

def main():
    good = True
    if not run.STYLED_ONLY:
        good = drawings(False, BATCHES)
    good = drawings(True, STYLED_BATCHES) and good
    sys.exit(not good)

if __name__ == '__main__': main()
