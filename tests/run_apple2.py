#!/usr/bin/env python3
"""Draw random strings with the Apple II (hi-res) library in sim65 and compare every pixel
with a plain model; then time typical text. Then the same for the styled text of pf_style.
Usage: run_apple2.py [--styled] [seed]   (--styled: only the styled part)"""
import os
import re
import subprocess
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCE = os.path.join(ROOT, 'src', 'cc65')
OUT = os.path.join(ROOT, 'build', 'tests')
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # font(), font_bytes(); run.rnd is our generator
from pf7 import pack, unpack

WIDTH, HEIGHT, PAGE = 280, 192, 0x2000
BATCHES, CASES = 12, 24
STYLED_BATCHES = BATCHES // 2
CLOCK = 1020484                 # Hz; the screen takes no cycles from the 6502
rnd, SEED = run.rnd, run.SEED


def line_address(line):
    return (line & 7) * 0x400 + (line >> 3 & 7) * 0x80 + (line >> 6) * 40


def random_font(height, first, count, wide):
    """A glyph is a list of rows, a row a list of pixels"""
    widths = [rnd.choice([0, 1, 2, 3, 4, 5, 5, 6, 6, 7]) for _ in range(count)]
    extra, most = 0, min(113, 255 - count)
    for glyph in range(count if wide else 0):
        width = rnd.randrange(8, 41)
        pieces = (width - 1) // 7
        if rnd.random() < 1 / 6 and extra + pieces <= most:
            widths[glyph] = width
            extra += pieces
    glyphs = [[[rnd.getrandbits(1) for _ in range(width)] for _ in range(height)]
              for width in widths]
    return height, first, height - 1, glyphs


def converted_font(height, wide):
    """A font in the Atari's format, through tools/pf7.py. The model gets the original."""
    font = run.font(height, 32, 96, wide)
    glyphs = [[[row[glyph] >> width - 1 - at & 1 for at in range(width)] for row in font['rows']]
              for glyph, width in enumerate(font['w'])]
    original = height, 32, height - 1, glyphs
    assert unpack(bytes(run.font_bytes(font))) == original, 'pf7.py misreads a font'
    return original


def styled(font, text, start, style, line=0):
    """run.styled() for this file's fonts. Underline is where the screen x is even."""
    height, first, baseline, glyphs = font
    packed = [[int(''.join(map(str, glyph[row])) or '0', 2) for glyph in glyphs]
              for row in range(height)]
    face = dict(h=height, first=first, count=len(glyphs),
                w=[len(glyph[0]) for glyph in glyphs], rows=packed)
    line, text, pad = run.styled(face, text, start, style, line, odd=0)
    width = line['w'][0]
    glyph = [[row[0] >> width - 1 - at & 1 for at in range(width)] for row in line['rows']]
    return (line['h'], line['first'], baseline, [glyph]), text, pad


def model(case, fonts):
    mode, left, right, top, bottom, number, start, line, text = case
    font = fonts[number]
    if mode >> 3:
        font, text, pad = styled(font, text, start, mode >> 3, line)
        mode &= 7
        line -= pad
    height, first, _, glyphs = font
    screen = bytearray(((at & 255) ^ ((at >> 8) * 37 + 11)) & 255 for at in range(PAGE))
    total = 0
    for char in text:
        if not 0 <= char - first < len(glyphs):
            continue
        rows = glyphs[char - first]
        for row in range(height):
            for column, ink in enumerate(rows[row]):
                across, down = start + total + column, line + row
                if not (left <= across < right and top <= down < bottom):
                    continue
                at, bit = line_address(down) + across // 7, 1 << across % 7
                was = bool(screen[at] & bit)
                ink = bool(ink)
                new = [was or ink, ink, not ink, was != ink, was and not ink][mode]
                screen[at] = screen[at] & ~bit | (bit if new else 0)
                if mode in (1, 2):
                    screen[at] &= 0x7F
        total += len(rows[0])
    return bytes(screen) + bytes([total & 255, total >> 8])


def simulate(cases, fonts, fill, name, styling=False):
    def word(value):
        return '%d,%d' % (value & 255, value >> 8 & 255)
    lines = ['cases:']
    for index, (mode, left, right, top, bottom, number, start, line, _) in enumerate(cases):
        lines.append(f' .byte {mode & 7},{mode >> 3},{word(left)},{word(right)},{top},{bottom}\n'
                     f' .addr font{number}\n .byte {word(start)},{word(line)}\n'
                     f' .addr text{index}')
    lines.append(' .byte $FF')
    data = [(f'font{index}', pack(*font)) for index, font in enumerate(fonts)] + \
           [(f'text{index}', case[8] + b'\0') for index, case in enumerate(cases)]
    for label, values in data:
        lines.append(label + ':')
        lines += [' .byte ' + ','.join(map(str, values[at:at + 32]))
                  for at in range(0, len(values), 32)]
    work = os.path.join(OUT, name)
    os.makedirs(work, exist_ok=True)
    with open(work + '/cases.inc', 'w') as target:
        target.write('\n'.join(lines) + '\n')
    extra = ['--asm-define', 'STYLED=1', SOURCE + '/pf_style.s'] if styling else []
    subprocess.run(['cl65', '-t', 'sim6502', '-o', work + '/test',
                    '--asm-include-dir', work, '--asm-include-dir', SOURCE,
                    '--asm-define', '__APPLE2__=1', '--asm-define', f'FILL={fill}', '--obj-path', work,
                    *extra, HERE + '/apple2_driver.s', SOURCE + '/propfont.s'], check=True, cwd=work)
    return subprocess.run(['sim65', '-c', '-x', '200000000', work + '/test'],
                          capture_output=True).stdout


def random_batch(batch, styling=False):
    rnd.seed(SEED * 1000 + batch + 500 * styling)
    heights = run.styled_heights(batch, 4) if styling else None
    fonts = [random_font(height, rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]),
                         rnd.random() < .5)
             for height in (heights[:2] if styling else rnd.sample(range(1, 17), 2))]
    fonts += [converted_font(heights[2 + wide] if styling else rnd.randrange(1, 17), wide)
              for wide in (False, True)]
    cases = []
    for index in range(CASES):
        number = rnd.randrange(len(fonts))
        height, first, _, glyphs = fonts[number]
        left, right = sorted(rnd.sample(range(WIDTH + 1), 2))
        top, bottom = sorted(rnd.sample(range(HEIGHT + 1), 2))
        if rnd.random() < .4:
            left, right, top, bottom = 0, WIDTH, 0, HEIGHT
        if rnd.random() < .1:
            right = min(WIDTH, left + rnd.randrange(9))
        text = bytes(rnd.randrange(1, 256) if rnd.random() < .1 else
                     first + rnd.randrange(len(glyphs)) & 255 or 1
                     for _ in range(rnd.choice([0, 1, 2, 5, 20, 70, 300])))
        start = rnd.choice([0, 1, 6, 7, rnd.randrange(-400, 300), rnd.randrange(-20, WIDTH)])
        line = rnd.choice([rnd.randrange(-20, HEIGHT + 5), rnd.randrange(top, bottom + 1)])
        if index % 4 == 3:  # short text over the left or right edge, widest glyphs
            widest = sorted(range(len(glyphs)), key=lambda glyph: len(glyphs[glyph][0]))[-12:]
            text = bytes(first + rnd.choice(widest) for _ in range(rnd.randrange(1, 4)))
            left, right, top, bottom = 0, WIDTH, 0, HEIGHT
            start = rnd.choice([rnd.randrange(-60, 1), rnd.randrange(WIDTH - 60, WIDTH + 4)])
        cases.append((rnd.randrange(5), left, right, top, bottom, number, start, line, text))
    if styling:
        cases = run.restyle(cases)
    label = f's{batch}' if styling else batch
    got = simulate(cases, fonts, 1, f'apple2-{label}', styling)
    size = PAGE + 2
    bad = [index for index, case in enumerate(cases)
           if got[index * size:(index + 1) * size] != model(case, fonts)]
    for index in bad[:3]:
        case = cases[index]
        print('FAIL batch', label, 'case', index, (case[0] & 7,) + case[1:],
              f'style {case[0] >> 3}' if styling else '')
    return len(cases), len(bad)


def timing(styling=False):
    """The same font, text and position as in run.py, so that the figures compare"""
    text = b'It was the best of times, it was the worst of times, it was'
    usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]

    def font(height, widths):
        rnd.seed(5)
        return height, 32, height - 1, [[[rnd.getrandbits(1) for _ in range(width)]
                                         for _ in range(height)] for width in widths]

    def cycles(count, string, mode, face):
        case = (mode, 0, WIDTH, 0, HEIGHT, 0, 3, 8, string)
        name = 'apple2-time-s' if styling else 'apple2-time'
        output = simulate([case] * count, [face], 0, name, styling)
        return int(re.search(rb'(\d+) cycles', output)[1])

    def report(name, mode, string, face, what):
        # pf_text_width runs in the driver too: about 38 cycles a character
        full = cycles(21, string, mode, face) - cycles(1, string, mode, face)
        none = cycles(21, b'', mode, face) - cycles(1, b'', mode, face)
        each = (full - none) / 20 / len(string)
        print(f'{name:7} {each:5.0f} cycles a character, {CLOCK / each:5.0f} a second ({what})')

    narrow = font(9, (usual * 6)[:96])
    if styling:
        short = text[:36]
        tall = font(11, (usual * 6)[:96])
        for name, style, face in (('bold', 1, narrow), ('italic', 2, narrow), ('b+i', 3, narrow),
                                  ('under', 4, narrow), ('strike', 8, narrow),
                                  ('outline', 16, narrow), ('dim', 32, narrow), ('b+i', 3, tall)):
            width = len(styled(face, short, 3, style)[0][3][0][0])
            assert 3 + width <= WIDTH, f'{name}: the text is {width} pixels wide'
            report(name, 1 | style << 3, short, face, f'{face[0]} rows, {len(short)} characters')
        return
    # 59 characters of this font are wider than the Apple's screen: 50 fit
    for name, mode in ('OR', 0), ('COPY', 1), ('INVERT', 2), ('XOR', 3), ('ERASE', 4):
        report(name, mode, text[:50], narrow, '9 rows, 50 characters')
    for height in 8, 11, 16:
        report('COPY', 1, text[:50], font(height, (usual * 6)[:96]), f'{height} rows, 50 characters')
    report('COPY', 1, text[:22], font(9, [12] * 96), '12 pixels wide, 9 rows, 22 characters')


def drawings(styling, batches):
    with Pool(4) as pool:
        results = pool.starmap(random_batch, [(batch, styling) for batch in range(batches)])
    total, wrong = map(sum, zip(*results))
    kind = 'styled' if styling else 'random'
    print(f'{total - wrong} of {total} {kind} drawings match the model', flush=True)
    return wrong


if __name__ == '__main__':
    wrong = 0
    if not run.STYLED_ONLY:
        wrong = drawings(False, BATCHES)
        timing()
    wrong += drawings(True, STYLED_BATCHES)
    timing(True)
    sys.exit(wrong > 0)
