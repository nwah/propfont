#!/usr/bin/env python3
"""Check tools/pfstretch.py: every glyph of its fonts against the original's, and random
strings in them drawn by the library in sim65 against a plain model, with each choice of
shift tables. Usage: run_stretch.py [seed]"""
import os
import random
import subprocess
import sys
from multiprocessing import Pool

ARGUMENTS = sys.argv[1:]
sys.argv[1:] = []               # run.py takes its seed from there

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # font_bytes(), build(), model()
import pfstretch

SEED = int(ARGUMENTS[0]) if ARGUMENTS else 1
FONTS = os.path.join(ROOT, 'fonts', 'x11')
OUT = os.path.join(ROOT, 'build', 'tests', 'stretch')
TOOL = os.path.join(ROOT, 'tools', 'pfstretch.py')
font_bytes = run.font_bytes


def read(font):
    """A .pf font as {code: (width, rows)}, each row a string of bits, and its header"""
    height, first, count, ascent = font[0] & 127, font[1], font[2], font[3]
    head, pieces = (5, count + font[4]) if font[0] & 128 else (4, count)
    assert pieces <= 255 and pieces - count <= 113
    assert len(font) == head + pieces * (height + 1), 'wrong size'
    glyphs = {}
    for glyph in range(count):
        column, rows, seen = glyph, [''] * height, set()
        while column is not None:
            assert column < pieces and column not in seen, 'bad link'
            seen.add(column)
            width = font[head + column]
            size = 8 if width >= 136 else width
            assert width <= 8 or width >= 136, 'bad width'
            for row in range(height):
                byte = f'{font[head + pieces + row * pieces + column]:08b}'
                assert '1' not in byte[size:], 'pixels past the width'
                rows[row] += byte[:size]
            column = count + width - 136 if width >= 136 else None
        glyphs[(first + glyph) & 255] = (len(rows[0]), rows)
    return (height, ascent, first, count), glyphs


def expanded(glyph, bits, color):
    width, rows = glyph
    on = format(color, f'0{bits}b')
    return width * bits, [''.join(on if pixel == '1' else '0' * bits for pixel in row)
                          for row in rows]


def wanted(glyphs, first, count, chars):
    """The codes that the stretched font should have, and each one's original glyph"""
    codes = [(first + i) & 255 for i in range(count)]
    if chars:
        inside = [code for code in range(chars[0], chars[1] + 1) if code in codes]
        codes = list(range(inside[0], inside[-1] + 1)) if inside else []
    height = len(next(iter(glyphs.values()))[1])
    return {code: glyphs.get(code, (0, [''] * height)) for code in codes}


def chains(glyphs):
    """Extra pieces needed without and with sharing"""
    every = [(width - at, tuple(row[at:] for row in rows))
             for width, rows in glyphs for at in range(8, width, 8)]
    return len(every), len(set(every))


def check(font, bits, color, chars=None):
    """Convert font and compare. Returns the new font, or None if it didn't fit, which is
    checked too."""
    (height, ascent, first, count), glyphs = read(font)
    want = {code: expanded(glyph, bits, color)
            for code, glyph in wanted(glyphs, first, count, chars).items()}
    shared = chains(want.values())[1]
    fits = shared <= min(113, 255 - len(want)) and all(w <= 255 for w, _ in want.values())
    try:
        data, number, extra, most = pfstretch.convert(font, bits, color, chars)
    except SystemExit as error:
        assert not fits, f'refused: {error}'
        assert '--chars' in str(error)
        if all(w <= 255 for w, _ in want.values()):
            assert f'{shared} extra pieces needed, at most {min(113, 255 - len(want))}' in str(error), \
                f'{shared}: {error}'
        return None
    assert fits, 'should not fit'
    header, got = read(data)
    assert header == (height, ascent, next(iter(want)), len(want)), header
    assert got == want, 'glyphs differ'
    assert number == len(want) and extra == shared == (data[4] if data[0] & 128 else 0)
    assert bool(data[0] & 128) == any(w > 8 for w, _ in want.values())
    return data


def random_font(rnd, count=None, first=None, widest=40):
    """A font, with wide glyphs, many of which end the same"""
    height = rnd.randrange(1, 17)
    count = count or rnd.randrange(1, 100)
    first = rnd.choice([1, 32, 65, 192, 250]) if first is None else first
    tails = [[''.join(rnd.choice('0001') for _ in range(32)) for _ in range(height)]
             for _ in range(3)]
    widths, rows, extra = [], [[] for _ in range(height)], 0
    for _ in range(count):
        width = rnd.choice([0, 1, 2, 3, 4, 5, 6, 7, 8])
        if widest > 8 and rnd.random() < .25:
            width = rnd.randrange(9, widest + 1)
            if extra + (width - 1) // 8 > min(113, 255 - count):
                width = 8
        extra += max(0, (width - 1) // 8)
        tail = rnd.choice(tails)
        size = rnd.randrange(0, min(width, 32) + 1) if rnd.random() < .7 else 0
        widths.append(width)
        for row in range(height):
            text = ''.join(rnd.choice('01') for _ in range(width - size))
            text += tail[row][32 - size:]
            rows[row].append(int(text or '0', 2))
    return bytes(font_bytes(dict(h=height, first=first, count=count, w=widths, rows=rows)))


def load(name):
    with open(os.path.join(FONTS, name + '.pf'), 'rb') as source:
        return source.read()


def glyph_tests():
    rnd = random.Random(SEED)
    names = sorted(name[:-3] for name in os.listdir(FONTS) if name.endswith('.pf'))
    done = fitted = 0
    for name in names:
        font = load(name)
        for bits in 2, 4:
            for chars in None, (ord('a'), ord('z')), (0x20, 0x5F):
                color = rnd.randrange(1, 1 << bits)
                done += 1
                fitted += check(font, bits, color, chars) is not None
    for bits in 2, 4:                                   # every color
        for color in range(1, 1 << bits):
            assert check(load('Helvetica-10'), bits, color, (ord('a'), ord('z')))
    for _ in range(300):
        font = random_font(rnd, widest=rnd.choice([8, 20, 40, 130]))
        bits = rnd.choice([2, 4])
        low, high = sorted(rnd.randrange(256) for _ in range(2))
        chars = rnd.choice([None, (low, high)])
        if chars and not wanted(read(font)[1], font[1], font[2], chars):
            continue
        done += 1
        fitted += check(font, bits, rnd.randrange(1, 1 << bits), chars) is not None
    print(f'{done} conversions of {len(names)} and random fonts: {fitted} fit and match, '
          f'{done - fitted} are refused as they should be')


def tool(*arguments):
    result = subprocess.run([sys.executable, TOOL, *map(str, arguments)], capture_output=True,
                            text=True)
    return result.returncode, result.stdout + result.stderr


def command_tests():
    source = os.path.join(FONTS, 'Helvetica-8.pf')
    target = os.path.join(OUT, 'command.pf')
    for text, chars in (('a-z', (97, 122)), ('0x20-0x5F', (32, 95)), ('32-95', (32, 95)),
                        ('0-9', (48, 57))):
        status, output = tool(f'--chars={text}', 4, 15, source, target)
        assert status == 0 and output.count('\n') == 1, output
        with open(target, 'rb') as result:
            assert result.read() == check(load('Helvetica-8'), 4, 15, chars), text
        assert f'{chars[1] - chars[0] + 1} characters' in output, output
    wide = os.path.join(OUT, 'wide.pf')
    with open(wide, 'wb') as result:                    # one glyph of 100 pixels
        result.write(bytes(font_bytes(dict(h=1, first=65, count=1, w=[100], rows=[[1]]))))
    errors = [((2, 0, source, target), 'COLOR must be 1 to 3'),
              ((2, 4, source, target), 'COLOR must be 1 to 3'),
              ((4, 16, source, target), 'COLOR must be 1 to 15'),
              ((3, 1, source, target), 'invalid choice'),
              (('--chars=z-a', 2, 1, source, target), 'not a range'),
              (('--chars=abc', 2, 1, source, target), 'not a range'),
              (('--chars=1-8', 2, 1, wide, target), 'no characters in that range'),
              ((4, 1, wide, target), '400 pixels wide, at most 255'),
              ((4, 1, os.path.join(FONTS, 'Times-17.pf'), target), 'extra pieces needed')]
    os.remove(target)
    for arguments, message in errors:
        status, output = tool(*arguments)
        assert status and message in output and 'Traceback' not in output, (arguments, output)
        assert not os.path.exists(target), arguments
    print(f'{len(errors)} errors and 4 forms of --chars are right')


def drawing_batch(seed, number, tables):
    """Strings in four stretched fonts, against run.py's model of the pixels stretched here"""
    rnd = random.Random(seed * 1000 + number)
    run.TABLES, run.out = tables, os.path.join(OUT, 'tables' + tables)
    fonts, packed = [], []
    for index in range(4):
        bits = 2 if (index + number) % 2 else 4
        color = rnd.randrange(1, 1 << bits)
        chars = None
        if index < 2:                                   # real fonts
            name = rnd.choice(['Helvetica-8', 'Helvetica-10', 'Times-10', 'Charter-8',
                               'Courier-10', 'Times-Italic-12'])
            font, chars = load(name), rnd.choice([(97, 122), (65, 90), (32, 95), (32, 126)])
            if check(font, bits, color, chars) is None:
                chars = (97, 122)
        else:
            font = random_font(rnd, count=rnd.randrange(10, 40), first=65, widest=40 // bits * 3)
        data = check(font, bits, color, chars)
        if data is None:
            font = random_font(rnd, count=12, first=65, widest=16)
            data = check(font, bits, color)
            chars = None
        (height, _, first, count), glyphs = read(font)
        want = [expanded(glyph, bits, color)
                for glyph in wanted(glyphs, first, count, chars).values()]
        fonts.append(dict(h=height, first=data[1], count=len(want), bits=bits, data=data,
                          w=[width for width, _ in want],
                          rows=[[int(rows[row] or '0', 2) for _, rows in want]
                                for row in range(height)]))
        separate, shared = chains(want)
        packed.append(separate - shared)
    run.font_bytes = lambda font: font['data']          # draw with the tool's own bytes
    cases = []
    for index in range(48):
        which = index % 4
        font = fonts[which]
        bits = font['bits']
        left, right = (bits * edge for edge in sorted(rnd.sample(range(320 // bits + 1), 2)))
        top, bottom = sorted(rnd.sample(range(run.LINES + 1), 2))
        if rnd.random() < .6:
            left, right, top, bottom = 0, 320, 0, run.LINES
        widest = sorted(range(font['count']), key=font['w'].__getitem__)[-10:]
        text = bytes((font['first'] + (rnd.choice(widest) if rnd.random() < .5 else
                                       rnd.randrange(font['count']))) & 255 or 1
                     for _ in range(rnd.choice([1, 2, 5, 12, 30, 80])))
        x = bits * rnd.randrange(-200 // bits, 320 // bits)
        y = rnd.randrange(-4, run.LINES - 4)
        cases.append((rnd.randrange(5), left, right, top, bottom, which, x, y, text))
    got = run.build(cases, fonts, 1, f'b{number}')
    size = run.LINES * 40 + 2
    bad = [i for i, case in enumerate(cases)
           if got[i * size:(i + 1) * size] != run.model(case, fonts)]
    for i in bad[:3]:
        print('FAIL batch', number, 'tables', tables, 'case', i, cases[i][:8])
    return len(cases), len(bad), sum(packed)


def drawing_tests():
    batches = [(SEED, number, tables) for tables, many in (('4', 6), ('2', 2), ('0', 2))
               for number in range(many)]
    with Pool(4) as pool:
        results = pool.starmap(drawing_batch, batches)
    total, bad, saved = map(sum, zip(*results))
    assert saved > 50, 'hardly any shared pieces drawn'
    print(f'{total - bad} of {total} drawings and widths in stretched fonts match the model '
          f'({saved} pieces saved by sharing)')
    return bad


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    glyph_tests()
    command_tests()
    sys.exit(drawing_tests() > 0)
