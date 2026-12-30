#!/usr/bin/env python3
"""Draw random strings with the MSX library that has all screens (PF_ALL) in openMSX and
compare all of VRAM with a plain model after every drawing; also check the width, that
register 14 is left at 0 and that the other set, IX and IY survive.
Batches for SCREEN 5 to 8 switch there with pf_set_graphics, some changing the page with
pf_set_screen between drawings. Those for SCREEN 2 (and 4) start right after pf_init or
switch with pf_set_graphics; SCREEN 2's also run on an MSX1, whose VDP is slower. The
"switch" batches go from screen to screen, resetting only some of the settings each time,
and ask for screens that aren't there.
VRAM is in the order of the CPU's addresses: openMSX's "VRAM" debuggable, which in SCREEN 7
and 8 is not the "physical VRAM", where the V9938 puts odd addresses in the second 64K.
Usage: run_msx2.py [--screen=N|switch] [--modes=LIST] [--styled] [--tables=K] [seed]
(--screen: only these batches; --modes: a custom library, such as 68 for PF_SCREEN6 and
PF_SCREEN8; --styled: only the styled drawings; --tables: PF_TABLES, 4, 2 or 0)"""
import collections, contextlib, os, random, subprocess, sys
from multiprocessing import Pool
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
sys.path[:0] = [here, os.path.join(root, 'tools')]
OPTIONS = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith(('--screen=', '--modes=')))
sys.argv = [a for a in sys.argv if not a.startswith(('--screen=', '--modes='))]  # not run.py's
import run
import run_msx as rm
from pfcol import columns
rnd, SEED, out = run.rnd, run.SEED, run.out

DRIVER, LIB = here + '/msx2_driver.asm', root + '/src/z88dk/propfont.asm'
# Pixels across, bits of a pixel, bytes of a line, bytes of a page, pages, lines of a 16K
# bank. SCREEN 2 and 4 have their own layout, and pf_set_screen takes an address
Screen = collections.namedtuple('Screen', 'width bits line page pages bank')
SCREENS = {5: Screen(256, 4, 128, 0x8000, 4, 128), 6: Screen(512, 2, 128, 0x8000, 4, 128),
           7: Screen(512, 4, 256, 0x10000, 2, 64), 8: Screen(256, 8, 256, 0x10000, 2, 64)}
PATTERNS = 2, 4                                     # the screens with 256x192 8x8 cells
ALL = 2, 4, 5, 6, 7, 8
H, VRAM, VRAM1 = 212, 0x20000, 0x4000
CASES, BASE, MOST = 30, 0xD000, 0x2000              # cases.bin in RAM
APP, WORK = 0x8000, 0xB000
# Batches by target: plain, styled
BATCHES = {2: (8, 4), 4: (2, 1), 5: (16, 8), 6: (16, 8), 7: (16, 8), 8: (16, 8), 'switch': (16, 8)}
# The page of each batch, by the number of pages; None: a page for every drawing, set with
# pf_set_screen
PAGES = {4: [0] * 8 + [1, 1, 2, 2, 3, 3, None, None], 2: [0] * 8 + [1] * 6 + [None, None]}
STYLED_PAGES = {4: [0, 0, 1, 2, 3, 3, None, None], 2: [0, 0, 1, 1, 1, 0, None, None]}
# A case's flags; PRE, in the screen's byte: pf_set_screen before the switch
SET_SCREEN, COLORS, MODE, STYLE, CLIP, FONT, SWITCH, BOGUS = (1 << n for n in range(8))
SETTINGS, PRE = COLORS | MODE | STYLE | CLIP, 0x80
# (text, background) that pf_set_graphics sets
DEFAULTS = {2: (0, 0), 4: (0, 0), 5: (15, 4), 6: (3, 1), 7: (15, 4), 8: (255, 3)}
UNKNOWN = 0, 1, 3, 9, 13, 128, 255
MODE_NAMES = 'OR', 'COPY', 'INVERT', 'XOR', 'ERASE'
SENTINELS = 0x1234, 0x5678, 0x9ABC, 0xDEF0, 0x2468          # BC', DE', HL', IX, IY
RESULTS = 12                    # the driver's bytes of results after VRAM and register 14

# value: pf_set_screen's HL; colors: (text, background); font: 0 or 1
Case = collections.namedtuple('Case', 'flags screen value bogus mode style colors l r t b x y '
                                      'text font')
Batch = collections.namedtuple('Batch', 'start value cases fonts data')

# 'length' is how many bytes of results there are at 'results'. The breakpoints but the first are
# set by that one: before the program is in place, the BIOS runs through addresses of empty
# slots. 'first' and 'when' are the conditions that keep those out
TCL = rm.TCL[:rm.TCL.index('debug set_bp %(case_done)d')] + '''
proc load {name debuggable address} {
    set f [open $name r]
    fconfigure $f -translation binary
    debug write_block $debuggable $address [read $f]
    close $f
}
debug set_bp %(loaded)d {%(first)s} {
    load cases.bin memory %(base)d
    debug set_bp %(fill_here)d {%(when)s} { load fill.bin VRAM 0 }
    debug set_bp %(case_done)d {%(when)s} {
        puts -nonewline $dump [debug read_block VRAM 0 %(vram)d]
        puts -nonewline $dump [binary format c %(r14)s]
        puts -nonewline $dump [debug read_block memory %(results)d %(length)d]
    }
    debug set_bp %(all_done)d {%(when)s} { set done 1; finish }
}
after realtime 60 { finish }
'''

def initial(size=VRAM):
    """What the emulator puts in VRAM before the drawings: noise, the same every time"""
    bits = random.Random(9938).getrandbits(8 * size)
    return bytearray(bits.to_bytes(size, 'little'))

def colors(screen, pair):
    """The bits of (text, background) that the screen has"""
    mask = (1 << SCREENS[screen].bits) - 1
    return pair[0] & mask, pair[1] & mask

def size_of(screen):
    return (256, 192) if screen in PATTERNS else (SCREENS[screen].width, H)

def serialise(start, value, cases, fonts):
    """cases.bin at BASE: count, the SCREEN to start in, pf_init's value, the cases, then the
    fonts in column order"""
    word = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
    at = [BASE + 4 + sum(22 + len(c.text) for c in cases)]
    at.append(at[0] + len(fonts[0]))
    body = b''.join(
        bytes([c.flags, c.screen]) + word(c.value) + bytes([c.bogus, c.mode, c.style,
        c.colors[1], c.colors[0]]) + word(c.l) + word(c.r) + bytes([c.t, c.b]) + word(c.x) +
        word(c.y) + word(at[c.font]) + c.text + b'\0' for c in cases)
    return bytes([len(cases), start]) + word(value) + body + b''.join(fonts)

def make_cases(screen, f):
    """run_msx's cases, as wide as the screen, many of them moved to where register 14
    changes and, on the 512 pixel screens, to the right half"""
    with setup(screen):
        cases = rm.make_cases(f)                    # rm.W is the screen's width
    if screen in PATTERNS: return cases
    m = SCREENS[screen]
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
def setup(screen, machine='C-BIOS_MSX2'):
    """run_msx set up for this screen (None: its own) and the machine, for as long as this
    lasts"""
    width, height = (256, 192) if screen is None else size_of(screen)
    ours = dict(W=width, H=height, CASES=CASES, TCL=TCL,
                MACHINE=['-machine', machine, '-carta', 'test.rom'])
    theirs = {name: getattr(rm, name) for name in ours}
    vars(rm).update(ours)
    try: yield
    finally: vars(rm).update(theirs)

def random_fonts(n, styling):
    """Two fonts, the first of a height of this batch"""
    heights = random.Random(SEED).sample(range(1, 17), 16)
    fonts = []
    for i, height in enumerate((heights[(n + 8 * styling) % 16], heights[(n + 5) % 16])):
        fonts.append(run.font(height, rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]),
                              bool(n + i & 1)))
    return fonts

def address(screen):
    """A value for pf_set_screen: a page, or SCREEN 2's pattern table"""
    if screen in PATTERNS: return rnd.choice([0, 0, 0x2000])
    return rnd.randrange(SCREENS[screen].pages)

def screen_batch(screen, n, styling, fonts, modes):
    """pf_init, then drawings in one screen. Return (start, pf_init's value, cases)"""
    start = modes[0]
    pages = None if screen in PATTERNS else SCREENS[screen].pages
    fixed = address(screen) if pages is None else (STYLED_PAGES if styling else PAGES)[pages][n]
    value = address(screen) if fixed is None else fixed
    pool = make_cases(screen, fonts[0])
    if styling: pool = run.restyle(pool)
    cases = []
    for i, (mode, l, r, t, b, x, y, text) in enumerate(pool):
        flags, own, pair = SETTINGS, value, (rnd.randrange(256), rnd.randrange(256))
        mode, style = mode & 7, mode >> 3
        if i == 0:
            flags |= FONT
            # else straight after pf_init, which applies its value
            if screen != start or n & 1: flags |= SWITCH
            if n % 4 in (1, 2): flags &= ~(COLORS | CLIP)     # the default ones
        if fixed is None:
            own = address(screen)
            flags |= SET_SCREEN
            if i and rnd.random() < .5:         # as the one before, but for the page
                flags &= ~SETTINGS
        cases.append(Case(flags, screen, own, 0, mode, style, pair, l, r, t, b, x, y, text, 0))
    return start, value, cases

def switch_batch(n, styling, fonts, modes):
    """Drawings that go from screen to screen. Return (start, pf_init's value, cases)"""
    start = screen = modes[0]
    value = now = address(screen)
    pools = {}
    for s in modes:
        pools[s] = make_cases(s, fonts[0])
        if styling: pools[s] = run.restyle(pools[s])
    cases = []
    for i in range(CASES):
        flags, pre, bogus = 0, 0, 0
        if (rnd.random() < .5) if i else n & 1:
            screen = rnd.choice(modes)
            flags |= SWITCH
        mode, l, r, t, b, x, y, text = pools[screen][i]
        mode, style = mode & 7, mode >> 3
        if rnd.random() > .2:                   # else nothing is reset
            for flag in MODE, STYLE, CLIP, COLORS, FONT:
                if rnd.random() < .4: flags |= flag
        if not i: flags |= FONT
        # the value left from before may not be a page of this screen
        wrong = screen not in PATTERNS and (now & 255) >= SCREENS[screen].pages
        if wrong or rnd.random() < .25:
            flags |= SET_SCREEN
            now = address(screen)
            if flags & SWITCH and rnd.random() < .5: pre = PRE
        if rnd.random() < .2:
            flags |= BOGUS
            bogus = rnd.choice(UNKNOWN + tuple(s for s in ALL if s not in modes))
        cases.append(Case(flags, screen | pre, now, bogus, mode, style,
                          (rnd.randrange(256), rnd.randrange(256)), l, r, t, b, x, y, text,
                          rnd.randrange(2)))
    return start, value, cases

def make_batch(target, n, styling=False, modes=ALL):
    """A batch of drawings for the screen target, or 'switch', with a library of these modes"""
    rnd.seed(SEED * 1000 + n + 500 * styling + 100000 * (9 if target == 'switch' else target))
    fonts = random_fonts(n, styling)
    start, value, cases = (switch_batch(n, styling, fonts, modes) if target == 'switch' else
                           screen_batch(target, n, styling, fonts, modes))
    data = [columns(bytes(run.font_bytes(f))) for f in fonts]
    while len(serialise(start, value, cases, data)) > MOST:     # shorten the longest text
        i = max(range(len(cases)), key=lambda i: len(cases[i].text))
        if len(cases[i].text) > 20:
            cases[i] = cases[i]._replace(text=cases[i].text[:len(cases[i].text) * 3 // 4])
        else: cases.pop()
    return Batch(start, value, cases, fonts, serialise(start, value, cases, data))

def model(screen, case, f, scr):
    """Draw one case, (mode and style, l, r, t, b, x, y, text, colors, page), into scr, in
    SCREEN 5 to 8. run_msx's model, on two 1-bit planes, says which pixels are text (copy)
    and which are box but not text (invert)."""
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

def assemble(d, batch, styling=False, modes=ALL, machine='C-BIOS_MSX2'):
    """Build test.rom in d; return what the TCL script needs."""
    os.makedirs(d, exist_ok=True)
    for old in 'app.bin', 'app.map', 'test.rom', 'vram.bin', 'fast.txt':
        if os.path.exists(f'{d}/{old}'): os.remove(f'{d}/{old}')
    small = machine == 'C-BIOS_MSX1'
    open(d + '/cases.bin', 'wb').write(batch.data)
    open(d + '/fill.bin', 'wb').write(initial(VRAM1 if small else VRAM))
    asm = lambda *a: subprocess.run(['z88dk-z80asm', '-b', '-O.', *a], cwd=d, check=True)
    extra = ['-DSTYLED', rm.STYLE_LIB] if styling else []
    screens = [s for s in modes if s != 4]                      # 4 is with 2
    defines = ['-DPF_ALL'] if modes == ALL else [f'-DPF_SCREEN{s}' for s in screens]
    drivers = [f'{root}/src/msx/pf_screen{s}.asm' for s in screens]
    asm('-m', f'-r=0x{APP:04X}', '-D__MSX__', *defines, '-DPF_TABLES=' + run.TABLES,
        f'-I{root}/src/z88dk', '-o=app.bin', DRIVER, LIB, *drivers, *extra)
    # run_msx's cartridge, but the program goes to APP
    open(d + '/rom.asm', 'w').write(open(rm.ROM).read().replace('$D400', f'${APP:04X}'))
    asm('-r=0x4000', '-I.', '-o=test.rom', 'rom.asm')
    size = os.path.getsize(d + '/app.bin')
    if APP + size > WORK: raise RuntimeError(f'{d}/app.bin runs into PF_WORK: {size} bytes')
    text = open(d + '/app.map').read()
    labels = {k: int(v, 16) for k, v in rm.re.findall(r'^(\w+)\s*=\s*\$([0-9A-F]+)', text, rm.re.M)}
    return dict(labels, length=RESULTS, base=BASE, vram=VRAM1 if small else VRAM,
                r14='0' if small else '[debug read {VDP regs} 14]',
                first='[reg SP] == 0xF380', when='')

def pixels(screen, got, want):
    """Describe where two dumps of VRAM differ"""
    if screen in PATTERNS:
        where = [a for a in range(len(want)) if got[a] != want[a]]
        return (f'{len(where)} bytes differ, ' +
                ', '.join(f'${a:05X} is {got[a]:02X} want {want[a]:02X}' for a in where[:4]))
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

def check(batch, dumps, registers=True, vram_size=VRAM):
    """Return [(case number, what differs)]. Follows what the library should remember, and
    carries on from the actual VRAM. The driver's results are the width and, with
    registers, BC', DE', HL', IX and IY after pf_draw."""
    size = vram_size + 1 + (RESULTS if registers else 2)
    scr, bad = initial(vram_size), []
    screen, value, font, mode, style = batch.start, batch.value, 0, 1, 0
    pair, clip = DEFAULTS[screen], (0, size_of(screen)[0], 0, size_of(screen)[1])
    for i, case in enumerate(batch.cases):
        if case.flags & SWITCH:
            screen = case.screen & ~PRE
            width, height = size_of(screen)
            scr, pair, clip = initial(vram_size), DEFAULTS[screen], (0, width, 0, height)
        if case.flags & SET_SCREEN: value = case.value
        if case.flags & FONT: font = case.font
        if case.flags & MODE: mode = case.mode
        if case.flags & STYLE: style = case.style
        if case.flags & COLORS: pair = case.colors
        if case.flags & CLIP: clip = case.l, case.r, case.t, case.b
        got = dumps[i * size:(i + 1) * size]
        if len(got) != size:
            bad.append((i, 'no dump')); continue
        f = batch.fonts[font]
        drawing = (mode | style << 3,) + clip + (case.x, case.y, case.text)
        if screen in PATTERNS:
            base = value & 0xFF00
            rm.model(drawing, f, scr, lambda px, py: base + rm.msx_address(px, py))
        else:
            model(screen, drawing + (pair, value & 0xFF), f, scr)
        what = []
        if got[:vram_size] != scr:
            what.append(pixels(screen, got[:vram_size], scr))
            scr = bytearray(got[:vram_size])
        if got[vram_size]: what.append(f'register 14 is {got[vram_size]}')
        words = [int.from_bytes(got[k:k + 2], 'little') for k in range(vram_size + 1, size, 2)]
        width = rm.width(drawing, f)
        if words[0] != width: what.append(f'width {words[0]}, want {width}')
        for name, g, w in zip(("BC'", "DE'", "HL'", 'IX', 'IY'), words[1:], SENTINELS):
            if g != w: what.append(f'{name} is ${g:04X}, want ${w:04X}')
        if what:
            bad.append((i, f'SCREEN {screen} mode {MODE_NAMES[mode]} clip {clip} x {case.x} y '
                        f'{case.y} style {style} color {pair} value ${value:04X} flags '
                        f'${case.flags:02X} screen byte {case.screen}, {len(case.text)} chars, '
                        f'height {f["h"]}: {"; ".join(what)}'))
    return bad

def job(target, n, styling, machine, modes):
    batch = make_batch(target, n, styling, modes)
    name = f'{target}-{"s" if styling else ""}{n}'
    if machine == 'C-BIOS_MSX1': name = 'msx1-' + name
    if modes != ALL: name = ''.join(map(str, modes)) + '-' + name
    d = os.path.join(out, 'screen' + name)
    labels = assemble(d, batch, styling, modes, machine)
    with setup(None, machine):
        dumps, fast, where, done = rm.emulate(d, labels)
    bad = check(batch, dumps, vram_size=labels['vram'])
    lines = [f'FAIL {name} case {i}: {what}' for i, what in bad[:3]]
    if fast:
        lines.append(f'{name}: {fast} too-fast accesses, first at {" ".join(where)}')
    if not done:
        lines.append(f'{name}: all_done not reached (see {d}/openmsx.log)')
    return len(batch.cases), len(bad), fast, done, lines

def main():
    modes = [int(c) for c in OPTIONS.get('modes', ''.join(map(str, ALL)))]
    if 2 in modes: modes.append(4)                  # one driver has both
    modes = tuple(s for s in ALL if s in modes)
    every = modes + ('switch',)
    screen = OPTIONS.get('screen')
    targets = every if screen is None else [screen if screen == 'switch' else int(screen)]
    if set(targets) - set(every): sys.exit(f'--screen must be one of {every}')
    kinds = [False, True][run.STYLED_ONLY:]
    groups = [(target, styling, 'C-BIOS_MSX2') for target in targets for styling in kinds]
    if 2 in targets:
        groups += [(2, styling, 'C-BIOS_MSX1') for styling in kinds]
    jobs = [(target, n, styling, machine, modes) for target, styling, machine in groups
            for n in range(BATCHES[target][styling])]
    with Pool(4) as pool: results = pool.starmap(job, jobs, chunksize=1)
    good = True
    for target, styling, machine in groups:
        ours = [r for j, r in zip(jobs, results)
                if (j[0], j[2], j[3]) == (target, styling, machine)]
        for r in ours:
            for line in r[4]: print(line)
        n, bad, fast = (sum(r[i] for r in ours) for i in range(3))
        name = target if target == 'switch' else f'SCREEN {target}'
        if machine == 'C-BIOS_MSX1': name += ' on an MSX1'
        print(f"{name}: {n - bad} of {n} {'styled' if styling else 'random'} "
              f'drawings match the model, {fast} too-fast VRAM accesses')
        good = good and not bad and not fast and all(r[3] for r in ours)
    sys.exit(not good)

if __name__ == '__main__': main()
