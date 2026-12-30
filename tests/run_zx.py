#!/usr/bin/env python3
"""Draw random strings with the ZX Spectrum library in z88dk-ticks and compare the whole
screen, attributes too, with a plain model; then time typical text. Then the same for the styled
text of pf_style, and both after pf_set_fixed. Usage: run_zx.py [--styled] [--tables=K] [seed]
(--styled: only the styled part; --tables: PF_TABLES, 4, 2 or 0)"""
import os
import re
import subprocess
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # font(), font_bytes(); run.rnd is our generator
import run_msx                  # model(), width(), serialise(), make_batch()
from pfcol import columns

DRIVER, LIB = HERE + '/zx_driver.asm', ROOT + '/src/z88dk/propfont.asm'
OUT = run.out
ORG, BASE, MOST = 0x8000, 0xA000, 0x4000    # program, cases.bin and its largest size
BITMAP, SIZE = 6144, 6912                   # without and with the attributes
BATCHES = run_msx.BATCHES
STYLED_BATCHES = run_msx.STYLED_BATCHES
CLOCK = 3500000                             # Hz
rnd = run.rnd


def address(px, py):
    """The byte of pixel (px, py), counted from the start of the screen"""
    return (py & 0xC0) << 5 | (py & 7) << 8 | (py & 0x38) << 2 | px >> 3


def pixel(at):
    """The leftmost pixel of the bitmap byte at this offset"""
    return (at & 31) * 8, (at >> 5 & 0xC0) | (at >> 2 & 0x38) | (at >> 8 & 7)


def initial():
    """The pattern the driver fills the screen and attributes with"""
    return bytearray((at * 37 + (at >> 8) * 11 + 5) & 255 for at in range(SIZE))


def assemble(styling=False, fixed=False):
    """Build the driver and the library once; return the program and its labels"""
    work = os.path.join(OUT, ('zx-styled' if styling else 'zx') + ('-fixed' if fixed else ''))
    extra = ['-DSTYLED', run_msx.STYLE_LIB] if styling else []
    extra += ['-DFIXED'] if fixed else []
    os.makedirs(work, exist_ok=True)
    for old in 'app.bin', 'app.map':
        if os.path.exists(f'{work}/{old}'):
            os.remove(f'{work}/{old}')
    subprocess.run(['z88dk-z80asm', '-b', '-m', f'-r=0x{ORG:04X}', '-D__SPECTRUM__', '-DPF_TABLES=' + run.TABLES,
                    f'-I{ROOT}/src/z88dk', '-O.', '-o=app.bin', DRIVER, LIB, *extra],
                   cwd=work, check=True)
    with open(work + '/app.bin', 'rb') as source:
        program = source.read()
    assert len(program) <= BASE - ORG, 'the program runs into cases.bin'
    with open(work + '/app.map') as source:
        labels = dict(re.findall(r'^(\w+)\s*=\s*\$([0-9A-F]+)', source.read(), re.M))
    return program, labels


def ticks(program, data, name, *options):
    """Run the program with cases.bin in z88dk-ticks; return what it prints.
    ticks exits with status 1 even when all is well, so the output is what counts."""
    work = os.path.join(OUT, name)
    os.makedirs(work, exist_ok=True)
    assert len(data) <= MOST, 'cases.bin is too long'
    with open(work + '/image.bin', 'wb') as target:
        target.write(program.ljust(BASE - ORG, b'\0') + data)
    return subprocess.run(['z88dk-ticks', '-l', f'0x{ORG:04X}', '-pc', f'{ORG:04X}', *options,
                           '-w', '10', 'image.bin'],
                          cwd=work, capture_output=True, timeout=120).stdout


def check(cases, font, dumps):
    """Return [(case number, what differs)]. Carries on from the actual screen."""
    screen, bad = initial(), []
    for index, case in enumerate(cases):
        got = dumps[index * (SIZE + 2):(index + 1) * (SIZE + 2)]
        if len(got) != SIZE + 2:
            bad.append((index, 'no dump'))
            continue
        run_msx.model(case, font, screen, address)
        width = run_msx.width(case, font)
        want = bytes(screen) + width.to_bytes(2, 'little')
        if got == want:
            continue
        wrong = [at for at in range(SIZE) if got[at] != want[at]]
        if not wrong:
            what = f'width {int.from_bytes(got[SIZE:], "little")}, want {width}'
        elif wrong[0] >= BITMAP:
            what = f'attribute {wrong[0] - BITMAP} changed, {len(wrong)} bytes differ'
        else:
            at = wrong[0]
            bit = 8 - (got[at] ^ want[at]).bit_length()
            across, down = pixel(at)
            what = (f'pixel x={across + bit} y={down} is {got[at] >> 7 - bit & 1}, '
                    f'{len(wrong)} bytes differ')
        bad.append((index, what))
        screen = bytearray(got[:SIZE])
    return bad


def random_batch(job):
    batch, program, labels, styling, pitch = job
    font, wide, cases, data = run_msx.make_batch(batch, BASE, MOST, styling, pitch)
    name = f'zx-s{batch}' if styling else f'zx{batch}'
    name += f'-fixed{pitch}' if pitch else ''
    output = ticks(program, data, name, '-end', labels['all_done'], '-iochar', '85')
    bad = check(cases, font, re.sub(rb'\d+\n\Z', b'', output))    # less the cycle count
    label = f's{batch}' if styling else batch
    lines = []
    for index, what in bad[:3]:
        case = cases[index]
        style = f' style {case[0] >> 3},' if styling else ''
        lines.append(f"FAIL batch {label} case {index}: mode,l,r,t,b,x,y={(case[0] & 7,) + case[1:7]} "
                     f"{len(case[7])} chars,{style} height {font['h']} wide {wide}: {what}")
    return len(cases), len(bad), lines


def timing(program, labels, styling=False):
    """The same font and position as in run.py, with as much of its text as fits.
    The T-states leave out contention: the ULA slowing down writes to screen memory."""
    text = b'It was the best of times, it was the worst of times, it was'
    usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]

    def font(height, widths):
        rnd.seed(5)
        face = run.font(height, 32, 96)
        face['w'] = widths
        face['rows'] = [[rnd.getrandbits(width) for width in widths] for _ in range(height)]
        return face

    def states(mode, string, face):
        case = (mode, 0, run_msx.W, 0, run_msx.H, 3, 8, string)
        data = run_msx.serialise([case], columns(bytes(run.font_bytes(face))), BASE)
        output = ticks(program, data, 'zx-time-s' if styling else 'zx-time', '-start', labels['draw_start'],
                       '-end', labels['draw_end'])
        return int(output)

    def report(name, mode, string, face, what):
        width = run_msx.width((mode, 0, 0, 0, 0, 0, 0, string), face)
        assert 3 + width <= run_msx.W, f'{what}: the text is {width} pixels wide'
        each = (states(mode, string, face) - states(mode, b'', face)) / len(string)
        print(f'{name:7} {each:5.0f} T-states a character, {CLOCK / each:5.0f} a second ({what})')

    narrow = font(9, [usual[i % 16] for i in range(96)])
    if styling:
        short = text[:36]
        tall = font(11, narrow['w'])
        for name, style, face in (('bold', 1, narrow), ('italic', 2, narrow), ('b+i', 3, narrow),
                                  ('under', 4, narrow), ('strike', 8, narrow),
                                  ('outline', 16, narrow), ('dim', 32, narrow), ('b+i', 3, tall)):
            report(name, 1 | style << 3, short, face, f"{face['h']} rows, {len(short)} characters")
        return
    for name, mode in ('OR', 0), ('COPY', 1), ('INVERT', 2), ('XOR', 3), ('ERASE', 4):
        report(name, mode, text[:46], narrow, '9 rows, 46 characters')
    for height in 8, 11, 16:
        report('COPY', 1, text[:46], font(height, narrow['w']), f'{height} rows, 46 characters')
    report('COPY', 1, text[:20], font(9, [12] * 96), '12 pixels wide, 9 rows, 20 characters')


def drawings(program, labels, styling, batches, fixed=False):
    with Pool(4) as pool:
        results = pool.map(random_batch,
                           [(batch, program, labels, styling, fixed and run.PITCHES[batch]) for batch in range(batches)])
    for result in results:
        for line in result[2]:
            print(line)
    total, wrong = (sum(result[i] for result in results) for i in range(2))
    kind = 'styled' if styling else 'random'
    print(f'{total - wrong} of {total} {kind} drawings{" after pf_set_fixed" if fixed else ""} match the model', flush=True)
    return wrong


if __name__ == '__main__':
    wrong = 0
    if not run.STYLED_ONLY:
        program, labels = assemble()
        wrong = drawings(program, labels, False, BATCHES)
        timing(program, labels)
    program, labels = assemble(True)
    wrong += drawings(program, labels, True, STYLED_BATCHES)
    timing(program, labels, True)
    for styling in [True] if run.STYLED_ONLY else [False, True]:
        wrong += drawings(*assemble(styling, True), styling, len(run.PITCHES), True)
    sys.exit(wrong > 0)
