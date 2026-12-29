#!/usr/bin/env python3
"""As run.py, for the Atari's GRAPHICS 15 and 7 (PF_COLOR): draw random strings and boxes of
wrapped text in random colors in sim65 and compare every pixel with a plain model; check the
C call of pf_set_colors; then time typical text.
Usage: run_color.py [--mads] [--styled] [--tables=K] [seed]   (--styled: only the styled part;
--mads: the version for MADS, not cc65; --tables: PF_TABLES, 4, 2 or 0)"""
import os, re, subprocess, sys
from multiprocessing import Pool
import mads
import run                          # it reads the same arguments
from run import font, font_bytes, styled, styled_heights, restyle, rnd
from run import MADS, SEED, TABLES, STYLED_ONLY

arguments = sys.argv[:]
import run_wrap                     # model(), random_text(); it changes sys.argv,
sys.argv[:] = arguments             # which the Pool's processes read

here, root = run.here, run.root
out = os.path.join(root, 'build', 'tests', 'color', 'mads' if MADS else '',
                   '' if TABLES == '4' else 'tables' + TABLES)
LINES, W, STRIDE, GUARD = 64, 160, 40, 40
OFFSETS = None, 0, 127, 80          # pf_set_screen, by bits 4-5 of a case's flags
OR, COPY, INVERT, XOR, ERASE = range(5)
NEVER, FIRST, AFTER_MODE, BEFORE_DRAW = range(4)    # when pf_set_colors is called
SAME_MODE, SAME_FONT = 4, 8                         # don't call pf_set_mode, pf_set_font
DEFAULT_COLORS = 0x10
NEWLINE, LINE_SIZE = 0x9B, 128

# A case: (mode | style << 3, l, r, t, b, font, x, y, text, colors, flags), and for a box
# of wrapped text also (width, height, spacing)


def pixel(mode, ink, was, color, paper):
    """The new color of a pixel in the text's box; ink: it is one of the text's"""
    if mode == COPY:
        return color if ink else paper
    if mode == INVERT:
        return paper if ink else color
    if not ink:
        return was
    if mode == OR:
        return color
    if mode == XOR:
        return was ^ color ^ paper
    return paper                    # ERASE


def draw(memory, start, stride, case, f, x, y, text, colors):
    """Draw text into memory, where the screen is at start; return its width"""
    mode, l, r, t, b = case[:5]
    if mode >> 3:
        f, text, pad = styled(f, text, x, mode >> 3, y)
        y -= pad
    mode &= 7
    color, paper = colors >> 4, colors & 3
    total = 0
    for c in text:
        g = c - f['first']
        if not 0 <= g < f['count']:
            continue
        width = f['w'][g]
        for row in range(f['h']):
            py = y + row
            if not t <= py < b:
                continue
            for i in range(width):
                px = x + total + i
                if not l <= px < r:
                    continue
                at = start + py * stride + px // 4
                shift = 6 - 2 * (px % 4)            # the leftmost pixel is in the top bits
                ink = f['rows'][row][g] >> (width - 1 - i) & 1
                was = memory[at] >> shift & 3
                new = pixel(mode, ink, was, color, paper)
                memory[at] = memory[at] & ~(3 << shift) | new << shift
        total += width
    return total


def draw_box(memory, start, stride, case, f, colors):
    """As pf_draw_box; return where in the text the rest starts, or $FFFF"""
    x, y, text = case[6:9]
    width, height, spacing = case[11:]
    lines = run_wrap.model(f, text, LINE_SIZE, width, case[0] >> 3, NEWLINE)[:-1]
    done, left = 0, height
    for rest, line in lines:
        if left < f['h']:
            return done
        draw(memory, start, stride, case, f, x, y, line, colors)
        step = spacing or f['h']
        y, left, done = y + step, max(0, left - step), rest
    return 0xFFFF


def model(case, fonts, colors, offset, stride, lines, guard):
    """What the driver should write: the screen with its surroundings, and a word"""
    region = 2 * guard + lines * stride
    memory = bytearray(((i & 255) ^ ((i >> 8) * 37 + 11)) & 255 for i in range(region))
    f = fonts[case[5]]
    if len(case) > 11:
        word = draw_box(memory, guard + offset, stride, case, f, colors)
    else:
        word = draw(memory, guard + offset, stride, case, f, *case[6:9], colors)
    return bytes(memory) + bytes([word & 255, word >> 8 & 255])


def build(cases, fonts, name, defines=(), sources=('cc65/propfont',), tables=TABLES,
          stride=STRIDE, lines=LINES, guard=GUARD):
    """Assemble the driver with these cases and the library; returns the program"""
    word = lambda v: '%d,%d' % (v & 255, v >> 8 & 255)
    source, texts = ['cases:'], {}
    for case in cases:
        m, l, r, t, b, fi, x, y, text, colors, flags = case[:11]
        label = texts.setdefault(bytes(text), f'text{len(texts)}')
        source.append(f' .byte {m & 7},{m >> 3},{word(l)},{word(r)},{t},{b}\n .addr font{fi}\n'
                      f' .byte {word(x)},{word(y)}\n .addr {label}\n .byte {colors},{flags}')
        if len(case) > 11:
            source.append(f' .byte {word(case[11])},{case[12]},{case[13]}')
    source.append(' .byte $FF')
    data = [(f'font{i}', font_bytes(f)) for i, f in enumerate(fonts)]
    data += [(label, list(text) + [0]) for text, label in texts.items()]
    for label, v in data:
        source.append(label + ':')
        source += [' .byte ' + ','.join(map(str, v[k:k+32])) for k in range(0, len(v), 32)]
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    with open(d + '/cases.inc', 'w') as inc:
        inc.write('\n'.join(source) + '\n')
    options = []
    for define in [f'PF_TABLES={tables}', '__ATARI__=1', 'PF_COLOR=1', f'LINES={lines}',
                   f'STRIDE={stride}', f'GUARD={guard}', *defines]:
        options += ['--asm-define', define]
    library = (mads.library(d, tables, color=True) if MADS else
               [f'{root}/src/{s}.s' for s in sources])
    subprocess.run(['cl65', '-t', 'sim6502', '-o', d + '/t', '--asm-include-dir', d,
                    '--asm-include-dir', root + '/src/cc65', '--obj-path', d, *options,
                    here + '/color_driver.s', *library], check=True, cwd=d)
    return d + '/t'


def check(name, cases, fonts, stride=STRIDE, lines=LINES, guard=GUARD):
    """Run the cases and compare. Returns their number and the number of wrong ones."""
    box = len(cases[0]) > 11
    styling = any(case[0] >> 3 for case in cases)
    switching = any(case[10] >> 4 for case in cases)
    defines = (['STYLED=1'] * styling + ['BOX=1'] * box + ['SCREENS=1'] * switching +
               ['SET_STRIDE=1'] * (stride != STRIDE))
    sources = ['cc65/propfont'] + ['cc65/pf_style'] * styling
    if box:
        sources += ['cc65/pf_wrap', 'cc65/pf_box']
        sources += ['cc65/pf_wrap_styled', 'cc65/pf_box_styled'] * styling
    program = build(cases, fonts, name, defines, sources, stride=stride, lines=lines,
                    guard=guard)
    got = subprocess.run(['sim65', '-x', '400000000', program], capture_output=True).stdout
    region = 2 * guard + lines * stride
    size = region + 2
    colors, offset, bad = DEFAULT_COLORS, 0, []
    for i, case in enumerate(cases):
        if case[10] & 3:
            colors = case[9]
        if case[10] >> 4:
            offset = OFFSETS[case[10] >> 4]
        want = model(case, fonts, colors, offset, stride, lines, guard)
        have = got[i * size:(i + 1) * size]
        if have != want:
            bad.append((i, colors, have, want))
    for i, colors, have, want in bad[:3]:
        case = cases[i]
        differ = [k - guard for k in range(min(len(have), region)) if have[k] != want[k]]
        print('FAIL', name, 'case', i, '(mode, l, r, t, b, font, x, y)', (case[0] & 7,) + case[1:8],
              len(case[8]), 'chars', f'colors {colors:02x} flags {case[10]} style {case[0] >> 3}',
              f'box {case[11:]}' if box else '',
              f'first wrong bytes at {differ[:6]}' if differ else 'width or output missing')
    return len(cases), len(bad)


class Calls:
    """Chooses which of pf_set_colors, pf_set_mode and pf_set_font each case calls"""
    def __init__(self):
        self.mode = self.font = None

    def __call__(self, number, mode, fi):
        if self.mode is not None and rnd.random() < .3:
            mode = self.mode
        if self.font is not None and rnd.random() < .4:
            fi = self.font
        flags = SAME_MODE if mode == self.mode and rnd.random() < .7 else 0
        flags |= SAME_FONT if fi == self.font and rnd.random() < .8 else 0
        if number >= 4:             # the first ones are in the colors that pf_init sets
            flags |= rnd.choice([NEVER, NEVER, FIRST, AFTER_MODE, BEFORE_DRAW])
        self.mode, self.font = mode, fi
        colors = rnd.randrange(4) << 4 | rnd.randrange(4)
        return mode, fi, colors, flags


def random_fonts(heights):
    return [font(h, rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]), rnd.random() < .5)
            for h in heights]


def some_text(f, length):
    return bytes(rnd.randrange(1, 256) if rnd.random() < .1 else
                 f['first'] + rnd.randrange(f['count']) & 255 or 1 for _ in range(length))


def widest_text(f, length):
    widest = sorted(range(f['count']), key=f['w'].__getitem__)[-12:]
    return bytes(f['first'] + rnd.choice(widest) for _ in range(length))


def random_batch(name, number, styling=False, stride=STRIDE, lines=LINES, guard=GUARD,
                 screen=None, switching=False):
    """screen: the clip rectangle is this (width, height) in every case"""
    rnd.seed(SEED * 1000 + number)
    heights = styled_heights(number, 4) if styling else rnd.sample(range(1, 17), 4)
    fonts = random_fonts(heights)
    across = max(W, stride * 4) if stride != STRIDE else W
    cases, calls = [], Calls()
    for i in range(48):
        mode, fi, colors, flags = calls(i, rnd.randrange(5), rnd.randrange(4))
        f = fonts[fi]
        l, r = sorted(rnd.sample(range(across + 1), 2))
        t, b = sorted(rnd.sample(range(lines + 1), 2))
        if rnd.random() < .4:
            l, r, t, b = 0, across, 0, lines
        if rnd.random() < .1:
            r = min(across, l + rnd.randrange(9))
        text = some_text(f, rnd.choice([0, 1, 2, 5, 12, 35, 150, 300]))
        x = rnd.choice([0, 1, 3, 4, 7, 8, across - 1, across, rnd.randrange(-200, across + 10),
                        rnd.randrange(-20, across)])
        y = rnd.randrange(-20, lines + 5)
        if i % 4 == 3:          # short text over the left or right edge, widest glyphs
            text = widest_text(f, rnd.randrange(1, 4))
            l, r, t, b = 0, across, 0, lines
            x = rnd.choice([rnd.randrange(-60, 1), rnd.randrange(across - 60, across + 4)])
            y = rnd.randrange(lines - f['h'])
        if screen:
            l, r, t, b = 0, screen[0], 0, screen[1]
        if switching and rnd.random() < .5:
            flags |= rnd.randrange(1, 4) << 4
        cases.append((mode, l, r, t, b, fi, x, y, text, colors, flags))
    if styling:
        cases = restyle(cases)
    return check(name, cases, fonts, stride, lines, guard)


def box_batch(number):
    """Boxes of wrapped text, plain in the even batches and styled in the odd ones"""
    rnd.seed(SEED * 1000 + 800 + number)
    fonts = random_fonts(rnd.sample(range(1, 17), 3))
    cases, calls = [], Calls()
    for i in range(20):
        mode, fi, colors, flags = calls(i, rnd.randrange(5), rnd.randrange(3))
        width = rnd.randrange(30, W + 1) if rnd.random() < .9 else rnd.randrange(30)
        height = rnd.randrange(LINES + 20)
        spacing = rnd.choice([0, 0, rnd.randrange(1, 20)])
        if number % 2:
            mode |= rnd.randrange(64) << 3
        cases.append((mode, 0, W, 0, LINES, fi, rnd.randrange(-20, W - 20),
                      rnd.randrange(-10, LINES - 10),
                      run_wrap.random_text(fonts[fi], NEWLINE, 120), colors, flags,
                      width, height, spacing))
    return check(f'box{number}', cases, fonts)


def column_batch(half):
    """Every column of the screen as where the text starts, and as each side of the clip"""
    rnd.seed(SEED * 1000 + 900 + half)
    fonts = random_fonts(rnd.sample(range(1, 17), 4))
    cases, calls = [], Calls()
    for column in range(half * W // 2, (half + 1) * W // 2):
        for kind in 'x', 'left', 'right':
            mode, fi, colors, flags = calls(len(cases), rnd.randrange(5), rnd.randrange(4))
            f = fonts[fi]
            text = widest_text(f, 3) if rnd.random() < .5 else some_text(f, rnd.choice([2, 8, 60]))
            l, r, x = 0, W, rnd.randrange(-40, W)
            if kind == 'x':
                x = column
            elif kind == 'left':
                l = column
                r = min(W, l + rnd.choice([1, 2, rnd.randrange(1, W)]))
                x = l - rnd.randrange(30)
            else:
                r = column + 1
                l = max(0, r - rnd.choice([1, 2, rnd.randrange(1, W)]))
                x = r - rnd.randrange(30)
            cases.append((mode, l, r, 0, LINES, fi, x, rnd.randrange(-3, LINES - 8), text,
                          colors, flags))
    return check(f'c{half}', cases, fonts)


def drawings(pool, what, job, args):
    n, bad = map(sum, zip(*pool.starmap(job, args)))
    print(f'{n - bad} of {n} {what} drawings match the model', flush=True)
    return bad


C_TEST = '''#include <unistd.h>
#include "propfont.h"
static const unsigned char font[] = {2, 'A', 1, 1, 8, 0xF0, 0};
static unsigned char screen[40 * 32];
int main(void) {
    unsigned char i;
    pf_init(screen);
    pf_set_font(font);
    for (i = 0; i < 16; i++) {
        pf_set_colors(i >> 2, i & 3);
        pf_draw(0, i * 2, "A");
    }
    write(1, screen, sizeof screen);
    return 0;
}
'''


def c_test():
    """pf_set_colors(text, background) from C, with all 16 pairs"""
    d = os.path.join(out, 'c')
    os.makedirs(d, exist_ok=True)
    with open(d + '/colors.c', 'w') as source:
        source.write(C_TEST)
    options = []
    for define in f'PF_TABLES={TABLES}', '__ATARI__=1', 'PF_COLOR=1':
        options += ['--asm-define', define]
    subprocess.run(['cl65', '-t', 'sim6502', '-O', '-o', d + '/t', '-D', '__ATARI__', '-D',
                    'PF_COLOR', '-I', root + '/src/cc65', '--asm-include-dir', root + '/src/cc65',
                    '--obj-path', d, *options, d + '/colors.c', root + '/src/cc65/propfont.s',
                    root + '/src/cc65/propfont_c.s'], check=True, cwd=d)
    got = subprocess.run(['sim65', '-x', '10000000', d + '/t'], capture_output=True).stdout
    want = bytearray(40 * 32)
    for i in range(16):
        ink, paper = (i >> 2) * 0x55, (i & 3) * 0x55
        want[i * 80:i * 80 + 2] = ink, paper
        want[i * 80 + 40:i * 80 + 42] = paper, paper
    print('pf_set_colors from C', 'matches' if got == want else 'FAIL: differs from', 'the model')
    return got == want


# ---------------------------------------------------------------- times

def cycles(program):
    got = subprocess.run(['sim65', '-c', '-x', '400000000', program], capture_output=True).stdout
    return int(re.search(rb'(\d+) cycles', got)[1])


def per_character(mode, s, f):
    """Cycles for a character of s: pf_draw and pf_text_width, as in run.py"""
    def total(count, s):
        cases = [(mode, 0, W, 0, LINES, 0, 3, 8, s, 0, 0)] * count
        return cycles(build(cases, [f], 'time', ['TIMING=1']))
    full = (total(21, s) - total(1, s)) / 20
    none = (total(21, b'') - total(1, b'')) / 20
    return (full - none) / len(s)


def timing():
    rnd.seed(5)
    usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]
    s = b'It was the best of times, it'
    names = 'PF_OR', 'PF_COPY', 'PF_INVERT', 'PF_XOR', 'PF_ERASE'
    for height, modes in (9, range(5)), (8, [COPY]), (11, [COPY]):
        f = font(height, 32, 96)
        f['w'] = [usual[i % 16] for i in range(96)]
        f['rows'] = [[rnd.getrandbits(w) for w in f['w']] for _ in range(height)]
        for mode in modes:
            print(f'{names[mode]:13} {per_character(mode, s, f):5.0f} cycles a character '
                  f'({height} rows, {len(s)} characters)')

    def each(what, n):
        return cycles(build([], [], 'calls', [f'{what}={n}']))
    colors = (each('SETS', 11) - each('SETS', 1)) / 10 - 2          # its lda #
    init = (each('INITS', 11) - each('INITS', 1)) / 10 - 10         # pf_ptr
    print(f'pf_set_colors {colors:5.0f} cycles')
    print(f'pf_init       {init:5.0f} cycles')


if __name__ == '__main__':
    bad, good = 0, True
    os.makedirs(out, exist_ok=True)
    with Pool(4) as pool:
        if not STYLED_ONLY:
            bad += drawings(pool, 'random', random_batch, [(f'b{n}', n) for n in range(12)])
            bad += drawings(pool, 'every-column', column_batch, [(0,), (1,)])
        bad += drawings(pool, 'styled', random_batch,
                        [(f's{n}', 500 + n, True) for n in range(6)])
        if not STYLED_ONLY:
            bad += drawings(pool, 'wrapped box', box_batch, [(n,) for n in range(4)])
            # name, number, styling, stride, lines, guard, screen, switching
            bad += drawings(pool, 'pf_set_stride', random_batch,
                            [(f'stride{n}', 600 + n, False, n) for n in (44, 48)])
            bad += drawings(pool, 'pf_set_screen', random_batch,
                            [(f'screen{n}', 700 + n, False, STRIDE, LINES, 160, None, True)
                             for n in range(2)])
            bad += drawings(pool, 'GRAPHICS 7', random_batch,
                            [(f'gr7-{n}', 750 + n, False, STRIDE, 96, GUARD, (W, 96))
                             for n in range(2)])
    if not STYLED_ONLY:
        if not MADS:
            good = c_test()
        timing()
    sys.exit(bad > 0 or not good)
