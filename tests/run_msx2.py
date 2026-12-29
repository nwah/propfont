#!/usr/bin/env python3
"""Draw random strings with the MSX2's SCREEN 5, 6, 7 and 8 libraries in openMSX and compare
all 128K of VRAM with a plain model after every drawing; also check the width, that register
14 is left at 0 and that the other set, IX and IY survive. Some batches change the page with
pf_set_screen between drawings, and then often keep the colors, mode, style and clip.
Then drawings of the styled text of pf_style.
VRAM is in the order of the CPU's addresses: openMSX's "VRAM" debuggable, which in SCREEN 7
and 8 is not the "physical VRAM", where the V9938 puts odd addresses in the second 64K.
Usage: run_msx2.py [--screen=N] [--styled] [--tables=K] [seed]
(without --screen: all four; --styled: only the styled drawings; --tables: PF_TABLES, 4, 2
or 0)"""
import collections, contextlib, functools, os, random, subprocess, sys
from multiprocessing import Pool
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
sys.path[:0] = [here, os.path.join(root, 'tools')]
CHOSEN = [int(a[9:]) for a in sys.argv[1:] if a.startswith('--screen=')]
sys.argv = [a for a in sys.argv if not a.startswith('--screen=')]     # run.py has no such option
import run
import run_msx as rm
rnd, SEED, out = run.rnd, run.SEED, run.out

DRIVER, LIB = here + '/msx2_driver.asm', root + '/src/z88dk/propfont.asm'
# Pixels across, bits of a pixel, bytes of a line, bytes of a page, pages, lines of a 16K bank
Screen = collections.namedtuple('Screen', 'width bits line page pages bank')
SCREENS = {5: Screen(256, 4, 128, 0x8000, 4, 128), 6: Screen(512, 2, 128, 0x8000, 4, 128),
           7: Screen(512, 4, 256, 0x10000, 2, 64), 8: Screen(256, 8, 256, 0x10000, 2, 64)}
H, VRAM = 212, 0x20000
BATCHES, STYLED_BATCHES, CASES = 16, 8, 30
# The page of each batch, by the number of pages; None: a page for every drawing, set with
# pf_set_screen
PAGES = {4: [0] * 8 + [1, 1, 2, 2, 3, 3, None, None], 2: [0] * 8 + [1] * 6 + [None, None]}
STYLED_PAGES = {4: [0, 0, 1, 2, 3, 3, None, None], 2: [0, 0, 1, 1, 1, 0, None, None]}
SET_SCREEN, KEEP, DEFAULT = 1, 2, 4                 # a case's flags
# The two colour bytes of a case for pf_init's colors (see colors())
DEFAULTS = {5: (0xF4, 0), 6: (0x31, 0), 7: (0xF4, 0), 8: (0x03, 0xFF)}
MODES = 'OR', 'COPY', 'INVERT', 'XOR', 'ERASE'
SENTINELS = 0x1234, 0x5678, 0x9ABC, 0xDEF0, 0x2468          # BC', DE', HL', IX, IY
RESULTS = 12                    # the driver's bytes of results after VRAM and register 14

# 'length' is how many bytes of results there are at 'results'
TCL = rm.TCL[:rm.TCL.index('debug set_bp %(case_done)d')] + '''
debug set_bp %(fill_here)d {} {
    set f [open fill.bin r]
    fconfigure $f -translation binary
    debug write_block VRAM 0 [read $f]
    close $f
}
debug set_bp %(case_done)d {} {
    puts -nonewline $dump [debug read_block VRAM 0 131072]
    puts -nonewline $dump [binary format c [debug read {VDP regs} 14]]
    puts -nonewline $dump [debug read_block memory %(results)d %(length)d]
}
debug set_bp %(all_done)d {} { set done 1; finish }
after realtime 60 { finish }
'''

def initial():
    """What the emulator puts in VRAM before the drawings: noise, the same every time"""
    bits = random.Random(9938).getrandbits(8 * VRAM)
    return bytearray(bits.to_bytes(VRAM, 'little'))

def colors(screen, pair):
    """(text, background) of a case's two colour bytes: in SCREEN 8 the background's and the
    text's; else the byte of pf_set_colors, text * 16 + background, of which SCREEN 6 has
    only the low 2 bits of each"""
    if screen == 8: return pair[1], pair[0]
    mask = (1 << SCREENS[screen].bits) - 1
    return pair[0] >> 4 & mask, pair[0] & mask

def random_colors(screen):
    if screen == 8: return rnd.randrange(256), rnd.randrange(256)
    return rnd.randrange(256), 0

def serialise(screen, cases, font, base=rm.BASE, page=0):
    """cases.bin: font address, count, pf_init's page, cases, then the font in column order.
    A case is (mode and style, l, r, t, b, x, y, text, colors, page, flags); without the
    last three, only its size is right."""
    word = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
    body = b''
    for case in cases:
        mode, l, r, t, b, x, y, text = case[:8]
        pair, own, flags = case[8:] if len(case) > 8 else ((0, 0), 0, 0)
        body += (bytes([flags, own, mode & 7, mode >> 3, *pair]) + word(l) + word(r) +
                 bytes([t, b]) + word(x) + word(y) + text + b'\0')
    return word(base + 4 + len(body)) + bytes([len(cases), page]) + body + font

plain_cases = rm.make_cases

def make_cases(screen, f):
    """run_msx's cases, as wide as the screen, many of them moved to where register 14
    changes and, on the 512 pixel screens, to the right half"""
    m = SCREENS[screen]
    rnd.seed(rnd.getrandbits(32) * 10 + screen)     # each screen its own
    cases = plain_cases(f)                          # rm.W is m.width
    usual = [c for c in range(f['first'], min(256, f['first'] + f['count'])) if c]
    def text_of(lo, hi):
        return bytes(rnd.choice(usual or [1]) for _ in range(rnd.randrange(lo, hi)))
    for i in range(len(cases)):
        mode, l, r, t, b, x, y, text = cases[i]
        if m.width == 512 and i % 3 == 1:
            kind = i // 3 % 5
            y = rnd.randrange(-4, H - 4)
            t, b = 0, H
            if kind == 0:           # both edges of the clip in the right half
                l = rnd.randrange(256, 500)
                r = rnd.choice([512, rnd.randrange(l + 1, 513)])
                x = l - rnd.randrange(24)
                text = text_of(1, 60)
            elif kind == 1:         # text across x = 256
                l, r = 0, 512
                x = 256 - rnd.randrange(0, 90)
                text = text_of(20, 50)
            elif kind == 2:         # to the right edge, exactly
                l, r = rnd.choice([0, rnd.randrange(512)]), 512
                x = rnd.randrange(400, 512)
                text = text_of(25, 60)
            elif kind == 3:         # from left of 0 to right of 511
                l, r = 0, 512
                x = -rnd.randrange(1, 100)
                text = text_of(150, 220)
            else:                   # a narrow clip around a bit of the screen
                l = rnd.choice([255, 256, 257, 247, 264, 503, 504, 511, rnd.randrange(512)])
                r = min(512, l + rnd.randrange(1, 20))
                x = l - rnd.randrange(30)
                text = text_of(5, 20)
        if i % 3 == 0:              # across a bank's line
            edge = rnd.choice(range(m.bank, H, m.bank))
            y = edge - rnd.randrange(f['h'] + 1)
            t, b = (0, H) if rnd.random() < .5 else (rnd.randrange(edge),
                                                     rnd.randrange(edge + 1, H + 1))
            if i % 9 == 0:          # and over the right edge: the last byte of a bank is
                l, r = 0, m.width   # there, and writing or reading it steps register 14
                x = m.width - rnd.randrange(1, 60)
                text = text_of(8, 20)
        cases[i] = mode, l, r, t, b, x, y, text
    return cases

@contextlib.contextmanager
def setup(screen):
    """run_msx set up for this screen, for as long as this lasts"""
    ours = dict(W=SCREENS[screen].width, H=H, CASES=CASES, BATCHES=BATCHES,
                STYLED_BATCHES=STYLED_BATCHES, TCL=TCL,
                MACHINE=['-machine', 'C-BIOS_MSX2', '-carta', 'test.rom'],
                serialise=functools.partial(serialise, screen),
                make_cases=functools.partial(make_cases, screen))
    theirs = {name: getattr(rm, name) for name in ours}
    vars(rm).update(ours)
    try: yield
    finally: vars(rm).update(theirs)

def make_batch(screen, n, styling=False):
    """Return font, wide, cases and cases.bin"""
    with setup(screen):
        f, wide, plain, data = rm.make_batch(n, styling=styling)
    font = data[int.from_bytes(data[:2], 'little') - rm.BASE:]
    pages = SCREENS[screen].pages
    fixed = (STYLED_PAGES if styling else PAGES)[pages][n]
    first = rnd.randrange(pages) if fixed is None else fixed
    cases = []
    for i, case in enumerate(plain):
        pair, page, flags = random_colors(screen), first, 0
        if i == 0 and n % 4 == 1:           # pf_init's colors
            pair, flags = DEFAULTS[screen], DEFAULT
        if fixed is None:
            page, flags = rnd.randrange(pages), flags | SET_SCREEN
            if i and rnd.random() < .5:             # as the one before, but for the page
                flags |= KEEP
                before = cases[-1]
                case, pair = before[:5] + case[5:], before[8]
        cases.append(case + (pair, page, flags))
    return f, wide, cases, serialise(screen, cases, font, page=first)

def model(screen, case, f, scr):
    """Draw one case into scr. run_msx's model, on two 1-bit planes, says which pixels
    are text (copy) and which are box but not text (invert)."""
    m = SCREENS[screen]
    mode = case[0] & 7; fg, bg = colors(screen, case[8]); page = case[9]
    stride, per, mask = m.width // 8, 8 // m.bits, (1 << m.bits) - 1
    planes = []
    for plane_mode in 1, 2:             # PF_COPY, PF_INVERT
        plane = bytearray(stride * H)
        rm.model((case[0] & ~7 | plane_mode,) + case[1:8], f, plane,
                 lambda px, py: py * stride + (px >> 3))
        planes.append(plane)
    for i, (text, blank) in enumerate(zip(*planes)):
        if not text | blank: continue
        py, column = divmod(i, stride)
        for n in range(8):
            ink, paper = text & 0x80 >> n, blank & 0x80 >> n
            if not ink | paper: continue
            px = column * 8 + n
            a = page * m.page + py * m.line + px // per
            shift = (per - 1 - px % per) * m.bits
            was = scr[a] >> shift & mask
            if mode == 0: new = fg if ink else was
            elif mode == 1: new = fg if ink else bg
            elif mode == 2: new = bg if ink else fg
            elif mode == 3: new = was ^ fg ^ bg if ink else was
            else: new = bg if ink else was
            scr[a] = scr[a] & ~(mask << shift) | new << shift

def assemble(screen, d, data, styling=False):
    """Build test.rom in d; return the addresses of the public labels."""
    os.makedirs(d, exist_ok=True)
    for old in 'app.bin', 'app.map', 'test.rom', 'vram.bin', 'fast.txt':
        if os.path.exists(f'{d}/{old}'): os.remove(f'{d}/{old}')
    open(d + '/cases.bin', 'wb').write(data)
    open(d + '/fill.bin', 'wb').write(initial())
    asm = lambda *a: subprocess.run(['z88dk-z80asm', '-b', '-O.', *a], cwd=d, check=True)
    extra = ['-DSTYLED', rm.STYLE_LIB] if styling else []
    asm('-m', '-r=0xD400', '-D__MSX__', f'-DPF_SCREEN{screen}', '-DPF_TABLES=' + run.TABLES,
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

def pixels(screen, got, want):
    """Describe where two dumps of VRAM differ"""
    m = SCREENS[screen]
    per, mask = 8 // m.bits, (1 << m.bits) - 1
    where = []
    for start in range(0, VRAM, 256):
        if got[start:start + 256] == want[start:start + 256]: continue
        for a in range(start, start + 256):
            if got[a] == want[a]: continue
            page, py, column = a // m.page, a % m.page // m.line, a % m.line
            for n in range(per):
                shift = (per - 1 - n) * m.bits
                g, w = got[a] >> shift & mask, want[a] >> shift & mask
                if g != w: where.append((page, column * per + n, py, g, w))
    spots = ', '.join(f'page {p} x={x} y={y} is {g} want {w}' for p, x, y, g, w in where[:4])
    xs, ys = [p[1] for p in where], sorted({(p[0], p[2]) for p in where})
    return f'{len(where)} pixels differ, x {min(xs)}-{max(xs)}, (page, y) {ys[:6]}: {spots}'

def check(screen, cases, f, dumps, registers=True):
    """Return [(case number, what differs)]. Carries on from the actual VRAM. The driver's
    results are the width and, with registers, BC', DE', HL', IX and IY after pf_draw."""
    size = VRAM + 1 + (RESULTS if registers else 2)
    scr, bad = initial(), []
    for i, case in enumerate(cases):
        got = dumps[i * size:(i + 1) * size]
        if len(got) != size:
            bad.append((i, 'no dump')); continue
        model(screen, case, f, scr)
        what = []
        if got[:VRAM] != scr:
            what.append(pixels(screen, got[:VRAM], scr))
            scr = bytearray(got[:VRAM])
        if got[VRAM]: what.append(f'register 14 is {got[VRAM]}')
        words = [int.from_bytes(got[k:k + 2], 'little') for k in range(VRAM + 1, size, 2)]
        width = rm.width(case[:8], f)
        if words[0] != width: what.append(f'width {words[0]}, want {width}')
        for name, g, w in zip(("BC'", "DE'", "HL'", 'IX', 'IY'), words[1:], SENTINELS):
            if g != w: what.append(f'{name} is ${g:04X}, want ${w:04X}')
        if what: bad.append((i, '; '.join(what)))
    return bad

def describe(screen, n, i, case, f, wide):
    mode, l, r, t, b, x, y, text, pair, page, flags = case
    fg, bg = colors(screen, pair)
    return (f'SCREEN {screen} batch {n} case {i}: mode,l,r,t,b,x,y='
            f'{(MODES[mode & 7], l, r, t, b, x, y)} style {mode >> 3} color {fg} on {bg} '
            f'page {page} flags {flags}, {len(text)} chars, height {f["h"]} wide {wide}')

def batch(screen, n, styling=False):
    f, wide, cases, data = make_batch(screen, n, styling)
    d = os.path.join(out, f'screen{screen}-s{n}' if styling else f'screen{screen}-{n}')
    with setup(screen):
        dumps, fast, where, done = rm.emulate(d, assemble(screen, d, data, styling))
    if styling: n = f's{n}'
    bad = check(screen, cases, f, dumps)
    lines = [f'FAIL {describe(screen, n, i, cases[i], f, wide)}: {what}' for i, what in bad[:3]]
    if fast:
        lines.append(f'SCREEN {screen} batch {n}: {fast} too-fast accesses, first at '
                     f'{" ".join(where)}')
    if not done:
        lines.append(f'SCREEN {screen} batch {n}: all_done not reached (see {d}/openmsx.log)')
    return len(cases), len(bad), fast, done, lines

def main():
    screens = CHOSEN or list(SCREENS)
    if set(screens) - set(SCREENS): sys.exit('--screen must be 5, 6, 7 or 8')
    kinds = [False, True][run.STYLED_ONLY:]
    jobs = [(screen, n, styling) for screen in screens for styling in kinds
            for n in range(STYLED_BATCHES if styling else BATCHES)]
    with Pool(4) as pool: results = pool.starmap(batch, jobs, chunksize=1)
    good = True
    for screen in screens:
        for styling in kinds:
            ours = [r for job, r in zip(jobs, results) if (job[0], job[2]) == (screen, styling)]
            for r in ours:
                for line in r[4]: print(line)
            n, bad, fast = (sum(r[i] for r in ours) for i in range(3))
            print(f"SCREEN {screen}: {n - bad} of {n} {'styled' if styling else 'random'} "
                  'drawings match the model')
            print(f'SCREEN {screen}: {fast} too-fast VRAM accesses')
            good = good and not bad and not fast and all(r[3] for r in ours)
    sys.exit(not good)

if __name__ == '__main__': main()
