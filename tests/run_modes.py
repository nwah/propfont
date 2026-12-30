#!/usr/bin/env python3
"""As run.py, for the library with all of the Atari's graphics modes (PF_ALL), and the ones with
only PF_GR15 or PF_GR8: draw random strings and boxes of wrapped text in sim65, switching
between GRAPHICS 6, 7, 8, 14 and 15, and compare every pixel with a plain model; check the C
calls; then time typical text, next to the plain library's.
Usage: run_modes.py [--mads] [--styled] [--tables=K] [seed]   (--styled: only the styled part;
--mads: the version for MADS, not cc65; --tables: PF_TABLES, 4, 2 or 0)"""
import os, re, subprocess, sys
from multiprocessing import Pool
import mads
import run                          # it reads the same arguments
from run import font, font_bytes, styled, styled_heights, rnd
from run import MADS, SEED, TABLES, STYLED_ONLY

arguments = sys.argv[:]
import run_wrap                     # model(), random_text(); it changes sys.argv,
sys.argv[:] = arguments             # which the Pool's processes read

here, root = run.here, run.root
out = os.path.join(root, 'build', 'tests', 'modes', 'mads' if MADS else '',
                   '' if TABLES == '4' else 'tables' + TABLES)
OFFSETS = None, 0, 127, 80          # pf_set_screen, by bits 4-5 of a case's flags
OR, COPY, INVERT, XOR, ERASE = range(5)
NEVER, FIRST, AFTER_MODE, BEFORE_DRAW = range(4)    # when pf_set_colors is called
SAME_MODE, SAME_FONT, SAME_CLIP, LATE = 4, 8, 64, 128
KEEP_STYLE, NO_GRAPHICS = 0x80, 0xFF
NEWLINE, LINE_SIZE = 0x9B, 128
# GRAPHICS: bytes a line, bits a pixel, and the screen's size
MODES = {6: (20, 1, 160, 96), 7: (40, 2, 160, 96), 8: (40, 1, 320, 192),
         14: (20, 1, 160, 192), 15: (40, 2, 160, 192)}
BUILDS = {'PF_ALL': (6, 7, 8, 14, 15), 'PF_GR15': (7, 15), 'PF_GR8': (6, 8, 14)}


def initial(build):
    """The mode that pf_init starts in"""
    return 15 if build == 'PF_GR15' else 8


# A case is the calls to make before drawing: a dict with x, y, text, and any of mode, style,
# font, colors (when: FIRST, AFTER_MODE or BEFORE_DRAW), clip (l, r, t, b), graphics, late,
# stride, screen, box (width, height, spacing). What it doesn't call stays as it was.

class State:
    """What the library has been told"""
    def __init__(self, build):
        self.build = build
        self.mode, self.style, self.colors, self.offset, self.font = COPY, 0, 0x10, 0, None
        self.set_graphics(initial(build))

    def set_graphics(self, number):
        # the plain library only has the mode it starts in
        if number & 15 in BUILDS.get(self.build, (initial(self.build),)):
            self.graphics = number & 15
            self.stride, self.bits, width, height = MODES[self.graphics]
            self.clip = 0, width, 0, height

    def call(self, case):
        if 'graphics' in case:
            self.set_graphics(case['graphics'])
        for name in 'stride', 'clip', 'mode', 'style', 'colors', 'font':
            if name in case:
                setattr(self, name, case[name])
        if case.get('screen'):
            self.offset = OFFSETS[case['screen']]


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


def draw(memory, start, state, f, x, y, text):
    """Draw text into memory, where the screen is at start; return its width"""
    l, r, t, b = state.clip
    if state.style:
        f, text, pad = styled(f, text, x, state.style, y)
        y -= pad
    bits = state.bits
    color, paper = (state.colors >> 4, state.colors & 3) if bits == 2 else (1, 0)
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
                at = start + py * state.stride + px * bits // 8
                shift = 8 - bits - px * bits % 8    # the leftmost pixel is in the top bits
                ink = f['rows'][row][g] >> (width - 1 - i) & 1
                was = memory[at] >> shift & (1 << bits) - 1
                new = pixel(state.mode, ink, was, color, paper)
                memory[at] = memory[at] & ~((1 << bits) - 1 << shift) | new << shift
        total += width
    return total


def draw_box(memory, start, state, f, case):
    """As pf_draw_box; return where in the text the rest starts, or $FFFF"""
    x, y, text = case['x'], case['y'], case['text']
    width, height, spacing = case['box']
    lines = run_wrap.model(f, text, LINE_SIZE, width, state.style, NEWLINE)[:-1]
    done, left = 0, height
    for rest, line in lines:
        if left < f['h']:
            return done
        draw(memory, start, state, f, x, y, line)
        step = spacing or f['h']
        y, left, done = y + step, max(0, left - step), rest
    return 0xFFFF


def model(case, fonts, state, lines, stride, guard):
    """What the driver should write: the screen with its surroundings, and a word"""
    state.call(case)
    region = 2 * guard + lines * stride
    memory = bytearray(((i & 255) ^ ((i >> 8) * 37 + 11)) & 255 for i in range(region))
    start, f = guard + state.offset, fonts[state.font]
    if 'box' in case:
        word = draw_box(memory, start, state, f, case)
    else:
        word = draw(memory, start, state, f, case['x'], case['y'], case['text'])
    return bytes(memory) + bytes([word & 255, word >> 8 & 255])


def build(cases, fonts, name, modes='PF_ALL', defines=(), sources=('cc65/propfont',),
          tables=TABLES, stride=40, lines=64, guard=40):
    """Assemble the driver with these cases and the library (modes: its define, or None for
    the plain one); returns the program"""
    word = lambda v: '%d,%d' % (v & 255, v >> 8 & 255)
    source, texts = ['cases:'], {}
    for case in cases:
        label = texts.setdefault(bytes(case['text']), f'text{len(texts)}')
        l, r, t, b = case.get('clip', (0, 0, 0, 0))
        flags = (case.get('when', FIRST) if 'colors' in case else NEVER)
        flags |= SAME_MODE * ('mode' not in case) | SAME_FONT * ('font' not in case)
        flags |= SAME_CLIP * ('clip' not in case) | LATE * case.get('late', False)
        flags |= case.get('screen', 0) << 4
        source.append(f' .byte {case.get("mode", 0)},{case.get("style", KEEP_STYLE)},'
                      f'{word(l)},{word(r)},{t},{b}\n .addr font{case.get("font", 0)}\n'
                      f' .byte {word(case["x"])},{word(case["y"])}\n .addr {label}\n'
                      f' .byte {case.get("colors", 0)},{flags},'
                      f'{case.get("graphics", NO_GRAPHICS)},{case.get("stride", 0)}')
        if 'box' in case:
            width, height, spacing = case['box']
            source.append(f' .byte {word(width)},{height},{spacing}')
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
    for define in [f'PF_TABLES={tables}', '__ATARI__=1', f'LINES={lines}', f'STRIDE={stride}',
                   f'GUARD={guard}', *([modes + '=1'] if modes else []), *defines]:
        options += ['--asm-define', define]
    library = (mads.library(d, tables, modes) if MADS else
               [f'{root}/src/{s}.s' for s in sources])
    subprocess.run(['cl65', '-t', 'sim6502', '-o', d + '/t', '--asm-include-dir', d,
                    '--asm-include-dir', root + '/src/cc65', '--obj-path', d, *options,
                    here + '/modes_driver.s', *library], check=True, cwd=d)
    return d + '/t'


def check(name, cases, fonts, modes='PF_ALL', stride=40, lines=64, guard=40):
    """Run the cases and compare. Returns their number and the number of wrong ones."""
    box = 'box' in cases[0]
    styling = any('style' in case for case in cases)
    switching = any('screen' in case for case in cases)
    defines = ['STYLED=1'] * styling + ['BOX=1'] * box + ['SCREENS=1'] * switching
    sources = ['cc65/propfont'] + ['cc65/pf_style'] * styling
    if box:
        sources += ['cc65/pf_wrap', 'cc65/pf_box']
        sources += ['cc65/pf_wrap_styled', 'cc65/pf_box_styled'] * styling
    program = build(cases, fonts, name, modes, defines, sources, stride=stride, lines=lines,
                    guard=guard)
    got = subprocess.run(['sim65', '-x', '1000000000', program], capture_output=True).stdout
    region = 2 * guard + lines * stride
    size = region + 2
    state, bad = State(modes), []
    for i, case in enumerate(cases):
        want = model(case, fonts, state, lines, stride, guard)
        have = got[i * size:(i + 1) * size]
        if have != want:
            bad.append((i, have, want,
                        f'GRAPHICS {state.graphics} stride {state.stride} mode {state.mode} '
                        f'style {state.style} colors {state.colors:02x} clip {state.clip}'))
    for i, have, want, what in bad[:3]:
        case = dict(cases[i], text=f'{len(cases[i]["text"])} chars')
        differ = [k - guard for k in range(min(len(have), region)) if have[k] != want[k]]
        print('FAIL', name, 'case', i, what, case,
              f'first wrong bytes at {differ[:6]}' if differ else 'width or output missing')
    return len(cases), len(bad)


class Cases:
    """Random calls. It keeps track of the mode and line length, to stay on the screen."""
    def __init__(self, modes, fonts, lines, strides=False, screens=False, styling=False,
                 only=None, switching=True, clipping=True):
        """only: stay in this mode"""
        self.modes, self.fonts, self.lines = modes, fonts, lines
        self.strides, self.screens, self.styling = strides, screens, styling
        self.only, self.switching, self.clipping = only, switching and not only, clipping
        self.state, self.cases = State(modes), []
        self.full = lines == 192        # all of each mode's screen is there

    def calls(self):
        """A new case, with everything but where and what to draw"""
        case, number = {}, len(self.cases)
        if self.only and not number:
            case['graphics'] = self.only
        elif self.switching and rnd.random() < .5:
            if rnd.random() < .15:      # not one of them: nothing changes
                case['graphics'] = rnd.choice(
                    [n for n in range(16) if n not in BUILDS[self.modes]]) + rnd.choice([0, 16])
            else:
                case['graphics'] = rnd.choice(BUILDS[self.modes]) + rnd.choice([0, 0, 16])
        if 'graphics' in case:
            case['late'] = rnd.random() < .5
        self.state.call(case)
        normal, bits = MODES[self.state.graphics][:2]
        if self.strides and ('graphics' in case or rnd.random() < .3):
            case['stride'] = rnd.choice([normal, normal + 4, 44, 48])
            self.state.stride = case['stride']
        height = MODES[self.state.graphics][3]
        self.across = self.state.stride * 8 // bits if self.strides else MODES[self.state.graphics][2]
        self.bottom = min(height, self.lines)
        # Without pf_set_clip the rectangle stays, which must be on the screen
        unset = not self.strides and ('graphics' not in case or self.full)
        if number == 0:
            unset = self.full
        if self.clipping and not (unset and rnd.random() < .5):
            l, r = sorted(rnd.sample(range(self.across + 1), 2))
            t, b = sorted(rnd.sample(range(self.bottom + 1), 2))
            if rnd.random() < .4:
                l, r, t, b = 0, self.across, 0, self.bottom
            if rnd.random() < .1:
                r = min(self.across, l + rnd.randrange(9))
            case['clip'] = l, r, t, b
        if not number or rnd.random() < .6:
            case['mode'] = rnd.randrange(5)
        if not number or rnd.random() < .5:
            case['font'] = rnd.randrange(len(self.fonts))
        if self.styling and (not number or rnd.random() < .6):
            case['style'] = 0 if rnd.random() < .1 else rnd.randrange(1, 64)
        # the first ones are in the colors that pf_init sets
        if self.modes != 'PF_GR8' and number >= 4:
            if rnd.random() < .5:
                case['colors'] = rnd.randrange(4) << 4 | rnd.randrange(4)
                case['when'] = rnd.choice([FIRST, AFTER_MODE, BEFORE_DRAW])
        if self.screens and rnd.random() < .5:
            case['screen'] = rnd.randrange(1, 4)
        self.state.call({k: v for k, v in case.items() if k not in ('graphics', 'stride')})
        self.cases.append(case)
        return case

    def font(self):
        return self.fonts[self.state.font]


def random_fonts(heights):
    return [font(h, rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]), rnd.random() < .5)
            for h in heights]


def some_text(f, length):
    return bytes(rnd.randrange(1, 256) if rnd.random() < .1 else
                 f['first'] + rnd.randrange(f['count']) & 255 or 1 for _ in range(length))


def widest_text(f, length):
    widest = sorted(range(f['count']), key=f['w'].__getitem__)[-12:]
    return bytes(f['first'] + rnd.choice(widest) for _ in range(length))


def random_batch(name, number, modes='PF_ALL', stride=40, lines=64, guard=40, **options):
    """options: as for Cases"""
    rnd.seed(SEED * 1000 + number)
    styling = options.get('styling', False)
    heights = styled_heights(number, 4) if styling else rnd.sample(range(1, 17), 4)
    batch = Cases(modes, random_fonts(heights), lines, **options)
    for i in range(48):
        case = batch.calls()
        f, across, bottom = batch.font(), batch.across, batch.bottom
        case['text'] = some_text(f, rnd.choice([0, 1, 2, 5, 12, 35, 150, 300]))
        case['x'] = rnd.choice([0, 1, 3, 4, 7, 8, across - 1, across,
                                rnd.randrange(-200, across + 10), rnd.randrange(-20, across)])
        case['y'] = rnd.choice([rnd.randrange(-20, bottom + 5), bottom - rnd.randrange(17)])
        if i % 4 == 1:          # in the rectangle, so that something is seen
            l, r, t, b = batch.state.clip
            case['text'] = some_text(f, rnd.choice([5, 12, 35]))
            case['x'] = l + rnd.randrange(-5, max(1, r - l - 8))
            case['y'] = t + rnd.randrange(-3, max(1, b - t - 3))
        if i % 4 == 3:          # short text over the left or right edge, widest glyphs
            case['text'] = widest_text(f, rnd.randrange(1, 4))
            case['x'] = rnd.choice([rnd.randrange(-60, 1), rnd.randrange(across - 60, across + 4)])
    return check(name, batch.cases, batch.fonts, modes, stride, lines, guard)


def box_batch(number, modes='PF_ALL'):
    """Boxes of wrapped text, plain in the even batches and styled in the odd ones"""
    rnd.seed(SEED * 1000 + 800 + number)
    batch = Cases(modes, random_fonts(rnd.sample(range(1, 17), 3)), 64, styling=number % 2 == 1)
    for i in range(20):
        case = batch.calls()
        across = batch.across
        width = rnd.randrange(30, across + 1) if rnd.random() < .9 else rnd.randrange(30)
        case['box'] = width, rnd.randrange(batch.bottom + 20), rnd.choice([0, 0, rnd.randrange(1, 20)])
        case['x'] = rnd.randrange(-20, across - 20)
        case['y'] = rnd.randrange(-10, batch.bottom - 10)
        case['text'] = run_wrap.random_text(batch.font(), NEWLINE, 120)
    return check(f'box{number}-{modes}', batch.cases, batch.fonts, modes)


def column_batch(graphics, part, modes='PF_ALL'):
    """Every column of the screen as where the text starts, and as each side of the clip"""
    rnd.seed(SEED * 1000 + 900 + graphics + part)
    batch = Cases(modes, random_fonts(rnd.sample(range(1, 17), 4)), 64, only=graphics,
                  clipping=False)
    across = MODES[graphics][2]
    for column in range(part * 80, part * 80 + 80):
        for kind in 'x', 'left', 'right':
            case = batch.calls()
            f = batch.font()
            case['text'] = (widest_text(f, 3) if rnd.random() < .5
                            else some_text(f, rnd.choice([2, 8, 60])))
            l, r, x = 0, across, rnd.randrange(-40, across)
            if kind == 'x':
                x = column
            elif kind == 'left':
                l = column
                r = min(across, l + rnd.choice([1, 2, rnd.randrange(1, across)]))
                x = l - rnd.randrange(30)
            else:
                r = column + 1
                l = max(0, r - rnd.choice([1, 2, rnd.randrange(1, across)]))
                x = r - rnd.randrange(30)
            case.update(clip=(l, r, 0, 64), x=x, y=rnd.randrange(-3, 56))
    return check(f'c{graphics}-{part}-{modes}', batch.cases, batch.fonts, modes)


def drawings(pool, what, job, jobs):
    """jobs: (arguments, keyword arguments)"""
    n, bad = map(sum, zip(*pool.starmap(call, [(job, a, k) for a, k in jobs])))
    print(f'{n - bad} of {n} {what} drawings match the model', flush=True)
    return bad


def call(job, args, keywords):
    return job(*args, **keywords)


def all_drawings(pool):
    bad = 0
    if not STYLED_ONLY:
        bad += drawings(pool, 'one mode', random_batch,
                        [((f'b{n}', n), dict(only=(6, 7, 8, 14, 15)[n % 5])) for n in range(10)])
        bad += drawings(pool, 'switching', random_batch,
                        [((f'w{n}', 100 + n), dict(lines=192)) for n in range(12)])
        bad += drawings(pool, 'pf_init alone', random_batch,
                        [((f'init{n}', 200 + n), dict(lines=192, switching=False,
                                                       clipping=n > 0)) for n in range(2)])
        bad += drawings(pool, 'every-column', column_batch,
                        [((15, part), {}) for part in range(2)] +
                        [((8, part), {}) for part in range(4)])
    bad += drawings(pool, 'styled', random_batch,
                    [((f's{n}', 500 + n), dict(lines=192, styling=True)) for n in range(6)])
    if STYLED_ONLY:
        return bad
    bad += drawings(pool, 'wrapped box', box_batch, [((n,), {}) for n in range(6)])
    bad += drawings(pool, 'pf_set_stride', random_batch,
                    [((f'stride{n}', 600 + n), dict(stride=48, strides=True)) for n in range(3)])
    bad += drawings(pool, 'pf_set_screen', random_batch,
                    [((f'screen{n}', 700 + n), dict(guard=160, screens=True))
                     for n in range(2)])
    for modes in 'PF_GR15', 'PF_GR8':
        jobs = [((f'w{n}-{modes}', 300 + n, modes), dict(lines=192, styling=n == 2))
                for n in range(3)]
        jobs += [((f'init-{modes}', 310, modes), dict(lines=192, switching=False,
                                                       clipping=False))]
        bad += drawings(pool, f'{modes}: switching and pf_init', random_batch, jobs)
        bad += drawings(pool, f'{modes}: wrapped box', box_batch, [((0, modes), {})])
    return bad


C_TEST = '''#include <unistd.h>
#include "propfont.h"
static const unsigned char font[] = {2, 'A', 1, 1, 8, 0xF0, 0};
static const unsigned char modes[] = {6, 7, 8, 14, 15 + 16};
static unsigned char screen[40 * 48];
int main(void) {
    unsigned char i;
    pf_init(screen);
    pf_set_font(font);
    pf_draw(32, 40, "A");               /* GRAPHICS 8, as pf_init leaves it */
    for (i = 0; i < 5; i++) {
        pf_set_graphics(modes[i]);
        pf_set_graphics(9);             /* ignored */
        pf_set_colors(3, 1);
        pf_draw(0, i * 4, "A");
    }
    pf_set_graphics(15);
    for (i = 0; i < 16; i++) {
        pf_set_colors(i >> 2, i & 3);
        pf_draw(16, i * 2, "A");
    }
    write(1, screen, sizeof screen);
    return 0;
}
'''


def c_test():
    """pf_set_graphics, and pf_set_colors(text, background) with all 16 pairs, from C"""
    d = os.path.join(out, 'c')
    os.makedirs(d, exist_ok=True)
    with open(d + '/c.c', 'w') as source:
        source.write(C_TEST)
    options = []
    for define in f'PF_TABLES={TABLES}', '__ATARI__=1', 'PF_ALL=1':
        options += ['--asm-define', define]
    subprocess.run(['cl65', '-t', 'sim6502', '-O', '-o', d + '/t', '-D', '__ATARI__', '-I',
                    root + '/src/cc65', '--asm-include-dir', root + '/src/cc65', '--obj-path', d,
                    *options, d + '/c.c', root + '/src/cc65/propfont.s',
                    root + '/src/cc65/propfont_c.s'], check=True, cwd=d)
    got = subprocess.run(['sim65', '-x', '10000000', d + '/t'], capture_output=True).stdout
    want = bytearray(40 * 48)

    def glyph(x, y, stride, bits, ink, paper):      # 8 pixels: 4 of ink, 4 of paper
        for row in range(2):
            at = (y + row) * stride + x * bits // 8
            left = ink if not row else paper
            if bits == 2:
                want[at:at + 2] = left * 0x55, paper * 0x55
            else:
                want[at] = 0xF0 if not row else 0
    glyph(32, 40, 40, 1, 1, 0)
    for i, graphics in enumerate((6, 7, 8, 14, 15)):
        stride, bits = MODES[graphics][:2]
        glyph(0, i * 4, stride, bits, 3, 1)
    for i in range(16):
        glyph(16, i * 2, 40, 2, i >> 2, i & 3)
    print('pf_set_graphics and pf_set_colors from C', 'match' if got == want
          else 'FAIL: differ from', 'the model')
    return got == want


# ---------------------------------------------------------------- times

def cycles(program):
    got = subprocess.run(['sim65', '-c', '-x', '400000000', program], capture_output=True).stdout
    return int(re.search(rb'(\d+) cycles', got)[1])


def per_character(modes, graphics, mode, s, f):
    """Cycles for a character of s: pf_draw and pf_text_width, as in run.py"""
    def total(count, s):
        case = dict(mode=mode, font=0, clip=(0, 160, 0, 64), x=3, y=8, text=s)
        if graphics:
            case['graphics'] = graphics
        return cycles(build([case] * count, [f], 'time', modes, ['TIMING=1']))
    full = (total(21, s) - total(1, s)) / 20
    none = (total(21, b'') - total(1, b'')) / 20
    return (full - none) / len(s)


def timing():
    rnd.seed(5)
    usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]
    s = b'It was the best of times, it'
    names = 'PF_OR', 'PF_COPY', 'PF_INVERT', 'PF_XOR', 'PF_ERASE'
    print(f'cycles a character, {len(s)} characters     plain   PF_ALL   PF_ALL')
    print(f"{'':39}GR.8     GR.8    GR.15")
    for height, modes in (9, range(5)), (8, [COPY]), (11, [COPY]):
        f = font(height, 32, 96)
        f['w'] = [usual[i % 16] for i in range(96)]
        f['rows'] = [[rnd.getrandbits(w) for w in f['w']] for _ in range(height)]
        for mode in modes:
            three = [per_character(*library, mode, s, f)
                     for library in ((None, None), ('PF_ALL', 8), ('PF_ALL', 15))]
            print(f'{names[mode]:10} {height:2} rows' + ' ' * 17 +
                  ''.join(f'{each:9.0f}' for each in three))

    def each(modes, what, n, *defines):
        return cycles(build([], [], 'calls', modes, [f'{what}={n}', *defines]))
    for number in 8, 15:
        switch = [each('PF_ALL', 'SWITCHES', n, f'SWITCH={number}') for n in (1, 11)]
        print(f'pf_set_graphics({number}) {(switch[1] - switch[0]) / 10 - 2:6.0f} cycles')
    colors = (each('PF_ALL', 'SETS', 11) - each('PF_ALL', 'SETS', 1)) / 10 - 2     # its lda #
    init = [(each(modes, 'INITS', 11) - each(modes, 'INITS', 1)) / 10 - 10          # pf_ptr
            for modes in (None, 'PF_ALL')]
    print(f'pf_set_colors      {colors:6.0f} cycles')
    print(f'pf_init            {init[1]:6.0f} cycles ({init[0]:.0f} in the plain library)')


if __name__ == '__main__':
    bad, good = 0, True
    os.makedirs(out, exist_ok=True)
    with Pool(4) as pool:
        bad = all_drawings(pool)
    if not STYLED_ONLY:
        if not MADS:
            good = c_test()
        timing()
    sys.exit(bad > 0 or not good)
