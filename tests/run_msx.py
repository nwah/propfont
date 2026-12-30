#!/usr/bin/env python3
"""Draw random strings with the MSX (SCREEN 2) library in openMSX and compare all
of VRAM with a plain model after every drawing; and check the fonts made from 8x8
characters, in z88dk-ticks. Then drawings of the styled text of pf_style.
Usage: run_msx.py [--styled] [--tables=K] [seed]
(--styled: only the styled drawings; --tables: PF_TABLES, 4, 2 or 0)"""
import os, random, re, subprocess, sys
from multiprocessing import Pool
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
sys.path[:0] = [here, os.path.join(root, 'tools')]
import run                      # font(), font_bytes(); run.rnd is our generator
from pfcol import columns
rnd, SEED = run.rnd, run.SEED

out = run.out
OPENMSX = '/Applications/openMSX.app/Contents/MacOS/openmsx'
DRIVER, LIB = here + '/msx_driver.asm', root + '/src/z88dk/propfont.asm'
ROM = root + '/demos/msx/rom.asm'
W, H, SIZE = 256, 192, 6144
BATCHES, CASES, BASE, MOST = 12, 40, 0x6000, 8192
STYLED_BATCHES = BATCHES // 2
STYLE_LIB = root + '/src/z88dk/pf_style.asm'
# How to start the emulator; run_adam.py has its own
NAME, MACHINE, ENV, SETUP = 'msx', ['-machine', 'C-BIOS_MSX1', '-carta', 'test.rom'], None, ''
BIOS_END = 0x8000               # accesses from below here are not ours and are not counted

def initial():
    return bytearray((a * 37 + (a >> 8) * 11 + 5) & 255 for a in range(SIZE))

def width(case, f):
    """What pf_text_width should return, or pf_styled_width if the mode has a style."""
    if case[0] >> 3:
        line = run.styled(f, case[7], case[5], case[0] >> 3)[0]
        return line['w'][0]
    return sum(f['w'][c - f['first']] for c in case[7]
               if 0 <= c - f['first'] < f['count']) & 0xFFFF

def msx_address(px, py):
    """The byte of pixel (px, py) in the SCREEN 2 pattern table."""
    return (py >> 3) * 256 + (px & 0xF8) + (py & 7)

def model(case, f, scr, address=msx_address):
    """Draw one case into scr; address(px, py) gives the screen's layout."""
    mode, l, r, t, b, x, y, text = case
    if mode >> 3:
        f, text, pad = run.styled(f, text, x, mode >> 3, y)
        mode &= 7; y -= pad
    rows = range(max(0, t - y), min(f['h'], b - y))
    if l >= r or not rows: return
    for c in text:
        g = c - f['first']
        if not 0 <= g < f['count']: continue
        w = f['w'][g]
        for i in range(max(0, l - x), min(w, r - x)):
            px = x + i; bit = 0x80 >> (px & 7)
            for row in rows:
                py = y + row; a = address(px, py)
                ink = f['rows'][row][g] >> (w - 1 - i) & 1
                if mode == 0:
                    if ink: scr[a] |= bit
                elif mode == 1: scr[a] = scr[a] | bit if ink else scr[a] & ~bit
                elif mode == 2: scr[a] = scr[a] & ~bit if ink else scr[a] | bit
                elif ink: scr[a] = scr[a] ^ bit if mode == 3 else scr[a] & ~bit
        x += w
        if x >= r: break

def serialise(cases, font, base=BASE):
    """cases.bin: font address, count, cases, then the font in column order."""
    word = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
    body = b''.join(bytes([m & 7, m >> 3]) + word(l) + word(r) + bytes([t, b]) + word(x) + word(y) +
                    text + b'\0' for m, l, r, t, b, x, y, text in cases)
    return word(base + 3 + len(body)) + bytes([len(cases)]) + body + font

def make_cases(f):
    cases = []
    for i in range(CASES):
        l, r = sorted(rnd.sample(range(W + 1), 2)); t, b = sorted(rnd.sample(range(H + 1), 2))
        if rnd.random() < .4: l, r, t, b = 0, W, 0, H
        if rnd.random() < .1: r = min(W, l + rnd.randrange(0, 9))
        text = bytes(rnd.randrange(1, 256) if rnd.random() < .1 else
                     f['first'] + rnd.randrange(f['count']) & 255 or 1
                     for _ in range(rnd.choice([0, 1, 2, 5, 20, 70, 300])))
        x = rnd.choice([0, 1, 7, 8, rnd.randrange(-400, W + 20), rnd.randrange(-20, W)])
        y = rnd.randrange(-20, H + 6)
        if i % 4 == 3:          # short text over the left or right edge, widest glyphs
            widest = sorted(range(f['count']), key=f['w'].__getitem__)[-12:]
            text = bytes(f['first'] + rnd.choice(widest) or 1 for _ in range(rnd.randrange(1, 4)))
            l, r, t, b = 0, W, 0, H
            x = rnd.choice([rnd.randrange(-60, 1), rnd.randrange(W - 60, W + 4)])
            y = rnd.randrange(0, H - f['h'])
        cases.append((rnd.randrange(5), l, r, t, b, x, y, text))
    return cases

def styled_height(n, plain):
    """The styled batches take the heights that the plain ones leave out, then others"""
    missing = [h for h in range(1, 17) if h not in plain]
    return (missing + random.Random(SEED).sample(plain, STYLED_BATCHES))[n]

def make_batch(n, base=BASE, most=MOST, styling=False, pitch=0):
    heights = random.Random(SEED).sample(range(1, 17), BATCHES)
    height = styled_height(n, heights) if styling else heights[n]
    rnd.seed(SEED * 1000 + n + 500 * styling + 250 * bool(pitch))
    wide = bool(n & 1)
    f = run.font(height, rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]), wide)
    if pitch: f = run.fixed_font(height, rnd.choice([1, 32, 65]), pitch)     # for pf_set_fixed
    data, cases = columns(bytes(run.font_bytes(f))), make_cases(f)
    if pitch: cases = [c[:7] + (run.inside(f, c[7]),) for c in cases]
    while len(serialise(cases, data, base)) > most:   # shorten the longest text, then drop cases
        i = max(range(len(cases)), key=lambda i: len(cases[i][7]))
        if len(cases[i][7]) > 20:
            cases[i] = cases[i][:7] + (cases[i][7][:len(cases[i][7]) * 3 // 4],)
        else: cases.pop()
    if styling: cases = run.restyle(cases)      # the same size
    return f, wide, cases, serialise(cases, data, base)

def assemble(d, data, styling=False):
    """Build test.rom in d; return the addresses of the public labels."""
    os.makedirs(d, exist_ok=True)
    for old in 'app.bin', 'app.map', 'test.rom', 'vram.bin', 'fast.txt':
        if os.path.exists(f'{d}/{old}'): os.remove(f'{d}/{old}')
    open(d + '/cases.bin', 'wb').write(data)
    asm = lambda *a: subprocess.run(['z88dk-z80asm', '-b', '-O.', *a], cwd=d, check=True)
    extra = ['-DSTYLED', STYLE_LIB] if styling else []
    asm('-m', '-r=0xD400', '-D__MSX__', '-DPF_TABLES=' + run.TABLES, f'-I{root}/src/z88dk',
        '-o=app.bin', DRIVER, LIB, *extra)
    asm('-r=0x4000', '-DCASES', '-I.', '-o=test.rom', ROM)
    rom = open(d + '/test.rom', 'rb').read()
    if len(rom) != 0x4000 or rom[BASE - 0x4000:][:len(data)] != data:
        raise RuntimeError(f'{d}/test.rom: want 16K with cases.bin at ${BASE:04X} (see {ROM})')
    text = open(d + '/app.map').read()
    return {k: int(v, 16) for k, v in re.findall(r'^(\w+)\s*=\s*\$([0-9A-F]+)', text, re.M)}

TCL = '''set save_settings_on_exit off
set renderer none
set throttle off
set fast 0
set where {}
set done 0
set dump [open vram.bin w]
fconfigure $dump -translation binary
proc too_fast {} {
    set pc [reg PC]
    if {$pc < %(bios_end)d} return
    incr ::fast
    if {$::fast <= 8} { lappend ::where [format 0x%%04X $pc] }
}
set VDP.too_fast_vram_access_callback too_fast
set closed 0
proc finish {} {
    if {$::closed} return
    set ::closed 1
    close $::dump
    set f [open fast.txt w]
    puts $f "$::fast $::done $::where"
    close $f
    exit
}
debug set_bp %(case_done)d {} {
    puts -nonewline $dump [debug read_block VRAM 0 6144]
    puts -nonewline $dump [debug read_block memory %(measured)d 2]
}
debug set_bp %(all_done)d {} { set done 1; finish }
after realtime 60 { finish }
'''

def emulate(d, labels):
    """Run test.rom; return the dumps, the too-fast count, its PCs and 'finished'."""
    open(d + '/t.tcl', 'w').write(TCL % dict(labels, bios_end=BIOS_END) + SETUP)
    with open(d + '/openmsx.log', 'wb') as log:
        try:
            subprocess.run([OPENMSX, *MACHINE, '-script', 't.tcl'], cwd=d, env=ENV, timeout=90, stdin=subprocess.DEVNULL,
                           stdout=log, stderr=log)
        except subprocess.TimeoutExpired: pass
    read = lambda p: open(p, 'rb').read() if os.path.exists(p) else b''
    note = read(d + '/fast.txt').decode().split()
    if not note: return read(d + '/vram.bin'), 0, [], False
    return read(d + '/vram.bin'), int(note[0]), note[2:], note[1] == '1'

def check(cases, f, dumps):
    """Return [(case number, what differs)]. Carries on from the actual screen."""
    scr, bad = initial(), []
    for i, case in enumerate(cases):
        got = dumps[i * (SIZE + 2):(i + 1) * (SIZE + 2)]
        if len(got) != SIZE + 2:
            bad.append((i, 'no dump')); continue
        model(case, f, scr)
        want, total = bytes(scr) + width(case, f).to_bytes(2, 'little'), []
        if got != want:
            a = next(a for a in range(SIZE + 2) if got[a] != want[a])
            if a < SIZE:
                diff = got[a] ^ want[a]; n = 8 - diff.bit_length()
                px, py = (a & 0xF8) + n, (a >> 8) * 8 + (a & 7)
                total = f'pixel x={px} y={py} is {got[a] >> (7 - n) & 1}, ' \
                        f'bytes {sum(p != q for p, q in zip(got[:SIZE], want))} differ'
            else:
                total = f'width {int.from_bytes(got[SIZE:], "little")}, want {width(case, f)}'
            bad.append((i, total))
            scr = bytearray(got[:SIZE])
    return bad

def batch(n, styling=False):
    f, wide, cases, data = make_batch(n, styling=styling)
    d = os.path.join(out, f'{NAME}-s{n}' if styling else f'{NAME}{n}')
    dumps, fast, where, done = emulate(d, assemble(d, data, styling))
    if styling: n = f's{n}'
    bad = check(cases, f, dumps)
    lines = []
    for i, what in bad[:3]:
        style = f' style {cases[i][0] >> 3},' if styling else ''
        lines.append(f"FAIL batch {n} case {i}: mode,l,r,t,b,x,y={(cases[i][0] & 7,) + cases[i][1:7]} "
                     f"{len(cases[i][7])} chars,{style} height {f['h']} wide {wide}: {what}")
    if fast: lines.append(f'batch {n}: {fast} too-fast accesses, first at {" ".join(where)}')
    if not done: lines.append(f'batch {n}: all_done not reached (see {d}/openmsx.log)')
    return len(cases), len(bad), fast, done, lines

def charset_test():
    """pf_from_charset and pf_from_full_charset, on a random character set"""
    rnd.seed(SEED)
    sets = [[rnd.getrandbits(8) & rnd.choice([0, 0x18, 0x3C, 0x7E, 0xFF, 0xF0, 0x01])
             for _ in range(8)] for _ in range(256)]
    for i in 1, 32, 127, 255: sets[i] = [0] * 8         # empty ones
    d = os.path.join(out, 'msx-charset'); os.makedirs(d, exist_ok=True)
    open(d + '/charset.bin', 'wb').write(bytes(sum(sets, [])))
    for old in 'app.bin', 'ram.bin':
        if os.path.exists(f'{d}/{old}'): os.remove(f'{d}/{old}')
    subprocess.run(['z88dk-z80asm', '-b', '-r=0x8000', '-D__MSX__', f'-I{root}/src/z88dk', '-I.', '-O.',
                    '-o=app.bin', here + '/msx_charset_driver.asm', root + '/src/z88dk/pf_charset.asm'],
                   cwd=d, check=True)
    subprocess.run(['z88dk-ticks', '-l', '0x8000', '-pc', '8000', '-end', '0000', '-output', 'ram.bin',
                    'app.bin'], cwd=d, capture_output=True, timeout=60)
    ram, good = open(d + '/ram.bin', 'rb').read(), True
    for first, count, at in (32, 96, 0xC000), (1, 255, 0xD000):
        widths, glyphs = [], []
        for c in sets[first:first + count]:
            used = [i for i in range(8) if any(row & 0x80 >> i for row in c)]
            left = used[0] if used else 0
            widths.append(min(used[-1] - left + 2, 8) if used else 4)
            glyphs += [row << left & 255 for row in c]
        want = bytes([8, first, count, 7] + widths + glyphs + [0x55])     # and nothing after it
        good = good and ram[at:at + len(want)] == want
    print('fonts from character sets', 'match' if good else 'FAIL: differ from', 'the model')
    return good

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
        good = NAME != 'msx' or charset_test()      # run_adam.py comes here too
        good = drawings(False, BATCHES) and good
    good = drawings(True, STYLED_BATCHES) and good
    sys.exit(not good)

if __name__ == '__main__': main()
