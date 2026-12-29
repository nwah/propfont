#!/usr/bin/env python3
"""Draw random strings with the C64 (bitmap mode) library in sim65 and compare every pixel
with a plain model; then test pf_from_charset and time typical text. Then drawings and timings
of the styled text of pf_style. Usage: run_c64.py [--styled] [--tables=K] [seed]
(--styled: only that part; --tables: PF_TABLES, 4, 2 or 0)"""
import os
import re
import subprocess
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCE = os.path.join(ROOT, 'src', 'cc65')
TARGET = os.path.join(ROOT, 'src', 'c64')
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # font(), font_bytes(); run.rnd is our generator
from pfpet import PETSCII, petscii

OUT = run.out

WIDTH, HEIGHT, SIZE = 320, 200, 0x2000      # the bitmap is 8000 of SIZE bytes
BATCHES, CASES = 12, 24
STYLED_BATCHES = BATCHES // 2
CLOCK = 1022727                 # Hz, NTSC; the screen takes about 6% more on the real machine
EDGES = [248, 255, 256, 257, 263, 264, 265]     # around byte column 32
rnd, SEED = run.rnd, run.SEED


def byte_address(x, line):
    return (line >> 3) * WIDTH + (x >> 3) * 8 + (line & 7)


def model(case, fonts):
    mode, left, right, top, bottom, number, start, line, text = case
    font = fonts[number]
    if mode >> 3:
        font, text, pad = run.styled(font, text, start, mode >> 3, line)
        mode &= 7
        line -= pad
    screen = bytearray(((at & 255) ^ ((at >> 8) * 37 + 11)) & 255 for at in range(SIZE))
    total = 0
    for char in text:
        glyph = char - font['first']
        if not 0 <= glyph < font['count']:
            continue
        width = font['w'][glyph]
        for row in range(font['h']):
            for column in range(width):
                across, down = start + total + column, line + row
                if not (left <= across < right and top <= down < bottom):
                    continue
                at, bit = byte_address(across, down), 0x80 >> (across & 7)
                was = bool(screen[at] & bit)
                ink = bool(font['rows'][row][glyph] >> (width - 1 - column) & 1)
                new = [was or ink, ink, not ink, was != ink, was and not ink][mode]
                screen[at] = screen[at] & ~bit | (bit if new else 0)
        total += width
    return bytes(screen) + bytes([total & 255, total >> 8])


def converted_font(height, wide):
    """A random ASCII font, and it put in PETSCII order by tools/pfpet.py"""
    font = run.font(height, 32, 96, wide)
    # in PETSCII order there are 187 glyphs, which leaves 68 extra pieces
    extra = 0
    for glyph, width in enumerate(font['w']):
        pieces = (width - 1) // 8 if width else 0
        if extra + pieces > 68:
            font['w'][glyph] = 8
            for row in font['rows']:
                row[glyph] >>= width - 8
        else:
            extra += pieces
    return font, petscii(bytes(run.font_bytes(font)))


def assemble(work, sources, *defines):
    options = [option for define in ('__C64__=1', 'PF_TABLES=' + run.TABLES) + defines
               for option in ('--asm-define', define)]
    subprocess.run(['cl65', '-t', 'sim6502', '-o', work + '/test',
                    '--asm-include-dir', work, '--asm-include-dir', SOURCE, '--obj-path', work]
                   + options + sources, check=True, cwd=work)


def simulate(cases, fonts, fill, name, styling=False):
    def word(value):
        return '%d,%d' % (value & 255, value >> 8 & 255)
    lines = ['cases:']
    for index, (mode, left, right, top, bottom, number, start, line, _) in enumerate(cases):
        lines.append(f' .byte {mode & 7},{mode >> 3},{word(left)},{word(right)},{top},{bottom}\n'
                     f' .addr font{number}\n .byte {word(start)},{word(line)}\n'
                     f' .addr text{index}')
    lines.append(' .byte $FF')
    data = [(f'font{index}', font if isinstance(font, bytes) else run.font_bytes(font)) for index, font in enumerate(fonts)] + \
           [(f'text{index}', list(case[8]) + [0]) for index, case in enumerate(cases)]
    for label, values in data:
        lines.append(label + ':')
        lines += [' .byte ' + ','.join(map(str, values[at:at + 32]))
                  for at in range(0, len(values), 32)]
    work = os.path.join(OUT, name)
    os.makedirs(work, exist_ok=True)
    with open(work + '/cases.inc', 'w') as target:
        target.write('\n'.join(lines) + '\n')
    sources, defines = [HERE + '/apple2_driver.s', SOURCE + '/propfont.s'], [f'FILL={fill}']
    if styling:
        sources.append(SOURCE + '/pf_style.s')
        defines.append('STYLED=1')
    assemble(work, sources, *defines)
    return subprocess.run(['sim65', '-c', '-x', '200000000', work + '/test'],
                          capture_output=True).stdout


def random_batch(batch, styling=False):
    rnd.seed(SEED * 1000 + batch + 500 * styling)
    *heights, height = run.styled_heights(batch, 4) if styling else rnd.sample(range(1, 17), 4)
    fonts = [run.font(height, rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]),
                      rnd.random() < .5) for height in heights]
    original, converted = converted_font(height, rnd.random() < .5)
    fonts.append(original)      # the model's; the simulator gets the converted one
    cases = []
    for index in range(CASES):
        number = rnd.randrange(len(fonts))
        font = fonts[number]
        height, first, widths = font['h'], font['first'], font['w']
        left, right = sorted(rnd.sample(range(WIDTH + 1), 2))
        top, bottom = sorted(rnd.sample(range(HEIGHT + 1), 2))
        if rnd.random() < .4:
            left, right, top, bottom = 0, WIDTH, 0, HEIGHT
        if rnd.random() < .1:
            right = min(WIDTH, left + rnd.randrange(9))
        text = bytes(rnd.randrange(1, 256) if rnd.random() < .1 else
                     first + rnd.randrange(font['count']) & 255 or 1
                     for _ in range(rnd.choice([0, 1, 2, 5, 20, 70, 300])))
        if font is original:    # printable ASCII only: the rest has no PETSCII code
            text = bytes(rnd.randrange(32, 127) for _ in text)
        start = rnd.choice([0, 1, 7, 8, rnd.randrange(-400, 340), rnd.randrange(-20, WIDTH),
                            rnd.choice(EDGES)])
        line = rnd.choice([rnd.randrange(-20, HEIGHT + 5), rnd.randrange(top, bottom + 1),
                           rnd.randrange(HEIGHT - 20, HEIGHT + 1)])
        if index % 4 == 1:  # the clip rectangle or the text starts around column 32
            left = rnd.choice(EDGES)
            right = rnd.choice([WIDTH, rnd.randrange(left, WIDTH + 1), left + rnd.randrange(9)])
            top, bottom = rnd.choice([(0, HEIGHT), (top, bottom)])
            start = rnd.choice([left, rnd.choice(EDGES), left - rnd.randrange(80)])
            if rnd.random() < .3:
                left, right = 0, WIDTH
            line = rnd.choice([rnd.randrange(top, bottom + 1), HEIGHT - height,
                               HEIGHT - rnd.randrange(1, height + 1)])
        if index % 4 == 3:  # short text over the left edge, column 32 or the right edge
            glyphs = range(95 if font is original else len(widths))     # no $7F
            widest = sorted(glyphs, key=widths.__getitem__)[-12:]
            text = bytes(first + rnd.choice(widest) for _ in range(rnd.randrange(1, 4)))
            left, right, top, bottom = 0, WIDTH, 0, HEIGHT
            start = rnd.choice([rnd.randrange(-60, 1), rnd.randrange(196, 260),
                                rnd.randrange(WIDTH - 60, WIDTH + 4)])
            line = rnd.choice([rnd.randrange(HEIGHT), HEIGHT - rnd.randrange(1, 17)])
        cases.append((rnd.randrange(5), left, right, top, bottom, number, start, line, text))
    if styling:
        cases = run.restyle(cases)
    label = f's{batch}' if styling else batch
    # the converted font's text is in PETSCII
    sent = [case[:8] + (bytes(PETSCII[char] for char in case[8]),) if fonts[case[5]] is original
            else case for case in cases]
    got = simulate(sent, fonts[:-1] + [converted], 1, f'c64-{label}', styling)
    size = SIZE + 2
    bad = [index for index, case in enumerate(cases)
           if got[index * size:(index + 1) * size] != model(case, fonts)]
    for index in bad[:3]:
        case = cases[index]
        print('FAIL batch', label, 'case', index, (case[0] & 7,) + case[1:8], len(case[8]), 'chars',
              f'style {case[0] >> 3}' if styling else '')
    return len(cases), len(bad)


def screen_code(char):
    """Where the C64's set with lowercase has a PETSCII character, or None"""
    if 0x20 <= char < 0x40:
        return char
    if 0x40 <= char < 0x60 or 0xA4 <= char < 0xC0:
        return char - 0x40
    if 0xC0 <= char < 0xFF:
        return char - 0x80
    return 0x5E if char == 0xFF else None


def charset_test():
    """pf_from_charset, on a random character set"""
    rnd.seed(SEED)
    chars = [[rnd.getrandbits(8) & rnd.choice([0, 0x18, 0x3C, 0x7E, 0xFF, 0xF0, 0x01])
              for _ in range(8)] for _ in range(256)]
    for code in 0, 1, 32, 90, 100, 127:     # empty ones: @, a, space, Z, _ and the last
        chars[code] = [0] * 8
    for code in 26, 33, 65, 94:             # and full-width ones: z, !, A, pi
        chars[code] = [0xFF] * 8
    work = os.path.join(OUT, 'c64-charset')
    os.makedirs(work, exist_ok=True)
    with open(work + '/charset.inc', 'w') as target:
        target.write(''.join(' .byte ' + ','.join(map(str, rows)) + '\n' for rows in chars))
    assemble(work, [HERE + '/charset_driver.s', TARGET + '/pf_charset.s', SOURCE + '/propfont.s'])
    got = subprocess.run(['sim65', work + '/test'], capture_output=True).stdout
    widths, glyphs = [], []
    for index in range(187):        # from $A4, past 255 to 0 and up to $5E
        code = screen_code((0xA4 + index) & 255)
        rows = [0] * 8 if code is None else chars[code]
        used = [at for at in range(8) if any(row & 0x80 >> at for row in rows)]
        left = used[0] if used else 0
        empty = 0 if code is None else 4
        widths.append(min(used[-1] - left + 2, 8) if used else empty)
        glyphs.append([row << left & 255 for row in rows])
    want = bytes([8, 0xA4, 187, 7] + widths + [glyph[row] for row in range(8) for glyph in glyphs])
    print('font from a character set', 'matches' if got == want else 'FAIL: differs from',
          'the model')
    return got == want


def timing(styling=False):
    """The same font, text and position as in run.py, so that the figures compare"""
    text = b'It was the best of times, it was the worst of times, it was'
    usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]

    def font(height, widths):
        rnd.seed(5)
        rows = [[rnd.getrandbits(width) for width in widths] for _ in range(height)]
        return dict(h=height, first=32, count=96, w=widths, rows=rows)

    def cycles(count, string, mode, face):
        case = (mode, 0, WIDTH, 0, HEIGHT, 0, 3, 8, string)
        name = 'c64-time-s' if styling else 'c64-time'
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
        short = text[:44]
        tall = font(11, (usual * 6)[:96])
        for name, style, face in (('bold', 1, narrow), ('italic', 2, narrow), ('b+i', 3, narrow),
                                  ('under', 4, narrow), ('strike', 8, narrow),
                                  ('outline', 16, narrow), ('dim', 32, narrow), ('b+i', 3, tall)):
            width = run.styled(face, short, 3, style)[0]['w'][0]
            assert 3 + width <= WIDTH, f'{name}: the text is {width} pixels wide'
            report(name, 1 | style << 3, short, face, f"{face['h']} rows, {len(short)} characters")
        return
    for name, mode in ('OR', 0), ('COPY', 1), ('INVERT', 2), ('XOR', 3), ('ERASE', 4):
        report(name, mode, text, narrow, '9 rows, 59 characters')
    for height in 8, 11, 16:
        report('COPY', 1, text, font(height, (usual * 6)[:96]), f'{height} rows, 59 characters')
    report('COPY', 1, text[:26], font(9, [12] * 96), '12 pixels wide, 9 rows, 26 characters')


def drawings(styling, batches):
    with Pool(4) as pool:
        results = pool.starmap(random_batch, [(batch, styling) for batch in range(batches)])
    total, wrong = map(sum, zip(*results))
    kind = 'styled' if styling else 'random'
    print(f'{total - wrong} of {total} {kind} drawings match the model', flush=True)
    return wrong


if __name__ == '__main__':
    wrong, good = 0, True
    if not run.STYLED_ONLY:
        wrong = drawings(False, BATCHES)
        good = charset_test()
        timing()
    wrong += drawings(True, STYLED_BATCHES)
    timing(True)
    sys.exit(wrong > 0 or not good)
