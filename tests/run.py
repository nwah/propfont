#!/usr/bin/env python3
"""Draw random strings with the library in sim65 and compare every pixel with a
plain model; then time typical text. Then the same for the styled text of pf_style, and
both for fonts with one width, after pf_set_fixed.
Usage: run.py [--mads] [--styled] [--tables=K] [seed]   (--styled: only the styled part;
--mads: the version for MADS, not cc65; --tables: PF_TABLES, 4, 2 or 0)"""
import os, random, re, subprocess, sys
import mads
from multiprocessing import Pool
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
MADS = '--mads' in sys.argv
TABLES = next((a[9:] for a in sys.argv if a.startswith('--tables=')), '4')
out = os.path.join(root, 'build', 'tests', 'mads' if MADS else '',
                   '' if TABLES == '4' else 'tables' + TABLES)
os.makedirs(out, exist_ok=True)
LINES, W = 64, 320
STYLED_ONLY = '--styled' in sys.argv
ARGS = [a for a in sys.argv[1:] if a not in ('--styled', '--mads', '--tables=' + TABLES)]
SEED = int(ARGS[0]) if ARGS else 1
BOLD, ITALIC, UNDERLINE, STRIKE, OUTLINE, DIM = 1, 2, 4, 8, 16, 32
PITCHES = 8, 6, 7, 12, 5, 1, 16, 9     # widths of fonts for pf_set_fixed, a batch each
rnd = random.Random(SEED)

def font(height, first, count, wide=False):
    widths = [rnd.choice([0, 1, 2, 3, 4, 5, 5, 6, 6, 7, 8]) for _ in range(count)]
    if wide:                    # about 1 in 6 glyphs, while the extra pieces fit
        extra, most = 0, min(113, 255 - count)
        for g in range(count):
            w = rnd.randrange(9, 41)
            if rnd.random() < 1 / 6 and extra + (w - 1) // 8 <= most:
                widths[g] = w; extra += (w - 1) // 8
    rows = [[rnd.getrandbits(w) if w else 0 for w in widths] for _ in range(height)]
    return dict(h=height, first=first, count=count, w=widths, rows=rows)

def fixed_font(height, first, pitch):
    """All glyphs of one width"""
    count = 96 if pitch > 8 else 191
    return dict(h=height, first=first, count=count, w=[pitch] * count,
                rows=[[rnd.getrandbits(pitch) for _ in range(count)] for _ in range(height)])

def inside(f, text):
    """Only the characters that are in the font, as pf_set_fixed needs"""
    return bytes(c for c in text if 0 <= c - f['first'] < f['count'])

def font_bytes(f):
    """Old format, or the wide one if any glyph is over 8 pixels. A row is an
    int as wide as its glyph; pieces are 8 pixels, the extra ones at the end."""
    count, widths, extra = f['count'], [], []
    rows = [([], []) for _ in range(f['h'])]
    for g, w in enumerate(f['w']):
        n = max(1, (w + 7) // 8); link = len(extra)
        pieces = [136 + link + i for i in range(n - 1)] + [w - 8 * (n - 1)]
        widths.append(pieces[0]); extra += pieces[1:]
        for row, (own, more) in zip(f['rows'], rows):
            data = (row[g] << (8 * n - w)).to_bytes(n, 'big')
            own.append(data[0]); more += data[1:]
    head = [f['h'], f['first'], count, f['h'] - 1]
    if extra: head = [f['h'] | 0x80] + head[1:] + [len(extra)]
    return head + widths + extra + sum((own + more for own, more in rows), [])

def library(d, *sources):
    """What cl65 needs to link with the library: these sources, or the version for MADS"""
    return mads.library(d, TABLES) if MADS else [f'{root}/src/{s}.s' for s in sources]

def styled(f, text, x, style, y=0, odd=1):
    """Styled text as plain text: a font of one glyph, the whole line, the text that
    draws it, and how many lines above y to draw it. Underline is where the screen x
    is odd (0: where it is even), dim where x + y is, after the lean."""
    h, bold = f['h'], style & BOLD
    lead = 1 if style & OUTLINE else 0
    pad = lead if h <= 14 else 0            # rows added above and below
    glyphs = [c - f['first'] for c in text if 0 <= c - f['first'] < f['count']]
    glyphs = [g for g in glyphs if f['w'][g]]
    total = lead + sum(f['w'][g] + bold + lead for g in glyphs) if glyphs else 0
    lean = (h - 1 + pad) // 3 if style & ITALIC and total else 0
    ink = [0] * (h + 2 * pad)
    for r in range(h):
        for g in glyphs:
            row = f['rows'][r][g]
            if bold: row |= row << 1        # one pixel wider: row << 1 is the original
            ink[r + pad] = ink[r + pad] << f['w'][g] + bold + lead | row << lead
    if style & OUTLINE and total:           # the leftmost pixel is the top bit
        padded = [0] + ink + [0]
        ink = [(above | below | row << 1 | row >> 1) & ~row & (1 << total) - 1
               for above, row, below in zip(padded, ink, padded[2:])]
    if style & STRIKE: ink[pad + h // 2] |= (1 << total) - 1
    lean_at = lambda r: max(0, (h - 1 - (r - pad)) // 3) if style & ITALIC else 0
    if style & DIM:
        ink = [line & sum(1 << total - 1 - i for i in range(total)
                          if (x + i + lean_at(r) + y - pad + r) % 2 == odd)
               for r, line in enumerate(ink)]
    if style & UNDERLINE:
        ink[pad + h - 1] |= sum(1 << total - 1 - i for i in range(total) if (x + i) % 2 == odd)
    rows = []
    for r, line in enumerate(ink):
        rows.append([line << lean - lean_at(r) if total else 0])
    return (dict(h=len(ink), first=1, count=1, w=[total + lean], rows=rows),
            b'\1' if total else b'', pad)

def restyle(cases):
    """Put a random style above the mode in each case's mode, rarely none"""
    return [(c[0] | (0 if rnd.random() < .1 else rnd.randrange(1, 64)) << 3,) + c[1:]
            for c in cases]

def styled_heights(n, count):
    """The font heights of styled batch n: batch after batch goes through all of 1-16"""
    order = random.Random(SEED).sample(range(1, 17), 16)
    return [order[(n * count + i) % 16] for i in range(count)]

def model(case, fonts):
    mode, l, r, t, b, fi, x, y, text = case; f = fonts[fi]
    if mode >> 3:
        f, text, pad = styled(f, text, x, mode >> 3, y)
        mode &= 7; y -= pad
    scr = bytearray(((i & 255) ^ ((i >> 8) * 37 + 11)) & 255 for i in range(LINES * 40))
    total = 0
    for c in text:
        g = c - f['first']
        if not 0 <= g < f['count']: continue
        for row in range(f['h']):
            for i in range(f['w'][g]):
                px, py = x + total + i, y + row
                if not (l <= px < r and t <= py < b): continue
                bit = 0x80 >> (px & 7); a = py * 40 + (px >> 3)
                ink = f['rows'][row][g] >> (f['w'][g] - 1 - i) & 1; was = scr[a] & bit
                new = [was or ink, ink, not ink, bool(was) != bool(ink), was and not ink][mode]
                scr[a] = scr[a] & ~bit | (bit if new else 0)
        total += f['w'][g]
    return bytes(scr) + bytes([total & 255, total >> 8])

def build(cases, fonts, fill, name, styling=False, fixed=False):
    w = lambda v: '%d,%d' % (v & 255, v >> 8 & 255)
    s = ['cases:']
    for i, (m, l, r, t, b, fi, x, y, text) in enumerate(cases):
        s.append(f' .byte {m & 7},{m >> 3},{w(l)},{w(r)},{t},{b}\n .addr font{fi}\n .byte {w(x)},{w(y)}\n .addr text{i}')
    s.append(' .byte $FF')
    data = [(f'font{i}', font_bytes(f)) for i, f in enumerate(fonts)] + \
           [(f'text{i}', list(c[8]) + [0]) for i, c in enumerate(cases)]
    for label, v in data:
        s.append(label + ':')
        s += [' .byte ' + ','.join(map(str, v[k:k+32])) for k in range(0, len(v), 32)]
    d = os.path.join(out, name); os.makedirs(d, exist_ok=True)
    open(d + '/cases.inc', 'w').write('\n'.join(s) + '\n')
    extra = ['--asm-define', 'PF_TABLES=' + TABLES]
    if styling: extra += ['--asm-define', 'STYLED=1']
    if fixed: extra += ['--asm-define', 'FIXED=1']
    sources = ['cc65/propfont'] + (['cc65/pf_style'] if styling else [])
    subprocess.run(['cl65', '-t', 'sim6502', '-o', d + '/t', '--asm-include-dir', d,
                    '--asm-include-dir', root + '/src/cc65', '--asm-define', '__ATARI__=1', '--asm-define', f'LINES={LINES}',
                    '--asm-define', f'FILL={fill}', '--obj-path', d,
                    *extra, here + '/driver.s', *library(d, *sources)], check=True, cwd=d)
    return subprocess.run(['sim65', '-c', '-x', '100000000', d + '/t'], capture_output=True).stdout

def random_batch(n, styling=False, pitch=0):
    rnd.seed(SEED * 1000 + n + 500 * styling + 250 * bool(pitch))
    heights = styled_heights(n, 4) if styling else rnd.sample(range(1, 17), 4)
    fonts = [font(h, rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]), rnd.random() < .5)
             for h in heights]
    if pitch:                   # without a space in the font, it is measured as usual
        fonts = [fixed_font(h, rnd.choice([1, 32, 65]), pitch) for h in heights]
    cases = []
    for i in range(48):
        f = rnd.randrange(4)
        l, r = sorted(rnd.sample(range(0, W + 1), 2)); t, b = sorted(rnd.sample(range(0, LINES + 1), 2))
        if rnd.random() < .4: l, r, t, b = 0, W, 0, LINES
        if rnd.random() < .1: r = min(W, l + rnd.randrange(0, 9))
        text = bytes(rnd.randrange(1, 256) if rnd.random() < .1 else
                     fonts[f]['first'] + rnd.randrange(fonts[f]['count']) & 255 or 1
                     for _ in range(rnd.choice([0, 1, 2, 5, 20, 70, 300])))
        x = rnd.choice([0, 1, 7, 8, rnd.randrange(-400, 340), rnd.randrange(-20, W)])
        y = rnd.randrange(-20, LINES + 5)
        if i % 4 == 3:          # short text over the left or right edge, widest glyphs
            d = fonts[f]; widest = sorted(range(d['count']), key=d['w'].__getitem__)[-12:]
            text = bytes(d['first'] + rnd.choice(widest) for _ in range(rnd.randrange(1, 4)))
            l, r, t, b = 0, W, 0, LINES
            x = rnd.choice([rnd.randrange(-60, 1), rnd.randrange(W - 60, W + 4)])
            y = rnd.randrange(0, LINES - d['h'])
        if pitch: text = inside(fonts[f], text)
        cases.append((rnd.randrange(5), l, r, t, b, f, x, y, text))
    if styling: cases = restyle(cases)
    name = f"{'s' if styling else 'b'}{n}" + (f'-fixed{pitch}' if pitch else '')
    got = build(cases, fonts, 1, name, styling, bool(pitch)); size = LINES * 40 + 2
    bad = [i for i, c in enumerate(cases) if got[i*size:(i+1)*size] != model(c, fonts)]
    for i in bad[:3]:
        print('FAIL batch', name, 'case', i, (cases[i][0] & 7,) + cases[i][1:8],
              len(cases[i][8]), 'chars', f'style {cases[i][0] >> 3}' if styling else '')
    return len(cases), len(bad)

def charset_test():
    """pf_from_charset and pf_from_intl_charset, on a random character set"""
    rnd.seed(SEED)
    sets = [[rnd.getrandbits(8) & rnd.choice([0, 0x18, 0x3C, 0x7E, 0xFF, 0xF0, 0x01])
             for _ in range(8)] for _ in range(128)]
    for i in 0, 64, 127: sets[i] = [0] * 8              # empty ones
    d = os.path.join(out, 'charset'); os.makedirs(d, exist_ok=True)
    open(d + '/charset.inc', 'w').write(
        ''.join(' .byte ' + ','.join(map(str, c)) + '\n' for c in sets))
    subprocess.run(['cl65', '-t', 'sim6502', '-o', d + '/t', '--asm-include-dir', d,
                    '--asm-include-dir', root + '/src/cc65', '--asm-define', '__ATARI__=1',
                    '--asm-define', 'PF_TABLES=' + TABLES, '--obj-path', d, here + '/charset_driver.s',
                    *library(d, 'atari/pf_charset', 'cc65/propfont')], check=True, cwd=d)
    got = subprocess.run(['sim65', d + '/t'], capture_output=True).stdout
    want = b''
    for first, count in (32, 96), (1, 128):
        widths, glyphs = [], []
        for code in range(first, first + count):
            code &= 127                                 # 128 is code 0
            c = sets[code + 64 if code < 32 else code - 32 if code < 96 else code]
            used = [i for i in range(8) if any(row & 0x80 >> i for row in c)]
            left = used[0] if used else 0
            widths.append(min(used[-1] - left + 2, 8) if used else 4)
            glyphs.append([row << left & 255 for row in c])
        want += bytes([8, first, count, 7] + widths + [g[row] for row in range(8) for g in glyphs])
    print('fonts from character sets', 'match' if got == want else 'FAIL: differ from', 'the model')
    return got == want

def timing(styling=False):
    rnd.seed(5)
    f = font(9, 32, 96); usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]
    f['w'] = [usual[i % 16] for i in range(96)]
    f['rows'] = [[rnd.getrandbits(w) for w in f['w']] for _ in range(9)]
    text = b'It was the best of times, it was the worst of times, it was'
    def cycles(cs, f):
        got = build(cs, [f], 0, 'time-s' if styling else 'time', styling)
        return int(re.search(rb'(\d+) cycles', got)[1])
    def per_character(mode, s, f):
        c = lambda n, s: cycles([(mode, 0, W, 0, LINES, 0, 3, 8, s)] * n, f)
        # pf_text_width runs in the driver too: about 38 cycles a character
        full = (c(21, s) - c(1, s)) / 20; none = (c(21, b'') - c(1, b'')) / 20
        return (full - none) / len(s)
    if styling:
        tall = dict(font(11, 32, 96), w=f['w'])
        tall['rows'] = [[rnd.getrandbits(w) for w in f['w']] for _ in range(11)]
        short = text[:44]
        for name, style, face in (('bold', 1, f), ('italic', 2, f), ('b+i', 3, f),
                                  ('under', 4, f), ('strike', 8, f), ('outline', 16, f), ('dim', 32, f),
                                  ('b+i', 3, tall)):
            assert 3 + styled(face, short, 3, style)[0]['w'][0] <= W, f'{name}: too wide'
            print(f'{name:7} {per_character(1 | style << 3, short, face):5.0f} cycles a character '
                  f"({face['h']} rows, {len(short)} characters)")
        return
    for name, mode in ('OR', 0), ('COPY', 1), ('INVERT', 2), ('XOR', 3), ('ERASE', 4):
        print(f'{name:7} {per_character(mode, text, f):5.0f} cycles a character (9 rows, 59 characters)')
    wide = dict(font(9, 32, 96), w=[12] * 96)
    wide['rows'] = [[rnd.getrandbits(12) for _ in range(96)] for _ in range(9)]
    print(f'COPY    {per_character(1, text[:26], wide):5.0f} cycles a 12-pixel character '
          '(wide font, 9 rows, 26 characters)')

def drawings(styling, batches, fixed=False):
    with Pool(4) as pool:
        results = pool.starmap(random_batch, [(n, styling, fixed and PITCHES[n]) for n in range(batches)])
    n, bad = map(sum, zip(*results))
    print(f"{n - bad} of {n} {'styled' if styling else 'random'} drawings{' after pf_set_fixed' if fixed else ''} match the model",
          flush=True)
    return bad

if __name__ == '__main__':
    bad, good = 0, True
    if not STYLED_ONLY:
        bad = drawings(False, 12)
        good = charset_test()
        timing()
    bad += drawings(True, 6)
    timing(True)
    if not STYLED_ONLY: bad += drawings(False, 8, True)
    bad += drawings(True, 8, True)
    sys.exit(bad > 0 or not good)
