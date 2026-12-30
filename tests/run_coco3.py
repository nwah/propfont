#!/usr/bin/env python3
"""Draw random strings with the CoCo library that has all modes (PF_ALL), on XRoar's CoCo 3,
and compare the screen, and the room around it, with a plain model: in each mode of
pf_set_graphics (0: PMODE 4, 1-4: HSCREEN 1-4), then switching between them. Then the same for
the styled text of pf_style, and briefly two libraries with only some modes. Then time typical
text, with the plain library's PMODE 4 beside it.
Usage: run_coco3.py [--mode=0-4]... [--styled] [--tables=0] [seed]
(--mode: only these modes, and no switching; --styled: only the styled part; --tables=0:
without the shift tables)"""
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# pf_set_graphics' number: (bytes a line, bits a pixel)
GRAPHICS = {0: (32, 1), 1: (80, 2), 2: (160, 4), 3: (80, 1), 4: (160, 2)}
NAMES = 'PMODE 4', 'HSCREEN 1', 'HSCREEN 2', 'HSCREEN 3', 'HSCREEN 4'
# Libraries: name: (defines, the modes in it)
BUILDS = {'all': (['-DPF_ALL'], (0, 1, 2, 3, 4)),
          'hscreen2': (['-DPF_HSCREEN2'], (2,)),
          'pmode4+hscreen3': (['-DPF_PMODE4', '-DPF_HSCREEN3'], (0, 3)),
          'plain': ([], (0,))}
CHOSEN = [int(a[7:]) for a in sys.argv if a.startswith('--mode=')]
sys.argv = [a for a in sys.argv if not a.startswith('--mode=')]     # run.py reads the rest
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # font(), font_bytes(), styled(); run.rnd is our generator
import run_coco                 # segments(), with_cases() is not used: CASES differs
import run_msx                  # width()
from pfcol import columns

rnd = run.rnd
TABLES = [] if run.TABLES == '4' else ['-DPF_TABLES=' + run.TABLES]
BUILD = os.path.relpath(run.out, ROOT) + '/coco3'
XROAR = run_coco.XROAR
CASES, MOST = 0x4C00, 0x1C00                # cases.bin and its largest size
STACK = 0x1600                              # the bss is below it
# What tests/coco3_driver.asm uses: the screen, and room around it
REGION, REGEND, SCREEN = 0x6800, 0xFC00, 0x6C00
MARGIN = SCREEN - REGION
MOVED = 200                                 # how far its pf_set_screen moves the screen
HEIGHT = 225                                # the tallest screen
LINES = (0, 1, 2, 7, 8, 100, 191, 192, 200, 224)     # the pf_line calls of the driver
PROBES = (0, 1, 2, 3, 4, 5, 9, 128, 255)    # and its pf_set_graphics calls
BATCHES, STYLED_BATCHES, COUNT = 8, 4, 16
SWITCHES, STYLED_SWITCHES = 6, 3            # batches that switch between the modes
CLOCKS = 1789772, 894886                    # Hz: double and normal speed
FIELD = 262 * 114                           # CPU cycles in a video field at double speed
FIELDS = 256                                # how long the driver times for
BEFORE, AFTER, SAME, REFONT, FROMC, NEWG, NOCLIP = 1, 2, 4, 8, 16, 32, 64   # a case's flags
KEEP, MOVE, BACK = 1, 2, 4                  # and its byte "more"
DRAW, NOTHING, INIT, COLORS, SWITCH = range(5)      # what a timing run calls: more >> 4
DEFAULT_COLORS = 0x10                       # what pf_init and pf_set_graphics set
LINK_SCRIPT = '''section bss,bss load 200
section start load 1600
section code
section rodata
section rwdata
entry start
'''
PATTERN = bytes((a & 255) ^ ((a >> 8) * 37 + 11) & 255 for a in range(REGION, REGEND))


def width_of(graphics):
    """The screen's width in pixels"""
    stride, bits = GRAPHICS[graphics]
    return stride * 8 // bits


def assemble(build_name, styling=False):
    """Build the driver and the library; return the program.
    Paths are relative to ROOT, the only directory the defoogi container sees."""
    tool = [] if shutil.which('lwasm') else ['defoogi']
    directory = f'{BUILD}-{build_name}' + ('-styled' if styling else '')
    multi = build_name != 'plain'
    sources = ['tests/coco3_driver.asm', 'src/cmoc/propfont.asm']
    sources += ['src/cmoc/propfont_c.asm'] if multi else []
    sources += ['src/cmoc/pf_style.asm'] if styling else []
    defines = BUILDS[build_name][0] + (['-DMULTI=1'] if multi else [])
    defines += ['-DSTYLED=1'] if styling else []

    def build(*command):
        subprocess.run(tool + list(command), cwd=ROOT, check=True)

    os.makedirs(os.path.join(ROOT, directory), exist_ok=True)
    for old in 'driver.bin', 'driver.map':
        if os.path.exists(f'{ROOT}/{directory}/{old}'):
            os.remove(f'{ROOT}/{directory}/{old}')
    objects = []
    for source in sources:
        objects.append(f'{directory}/{os.path.splitext(os.path.basename(source))[0]}.o')
        build('lwasm', '--format=obj', '--pragma=forwardrefmax', '-Isrc/cmoc', *defines, *TABLES,
              '-o', objects[-1], source)
    with open(f'{ROOT}/{directory}/test.link', 'w') as target:
        target.write(LINK_SCRIPT)
    build('lwlink', '--format=decb', f'--script={directory}/test.link',
          f'--map={directory}/driver.map', '-o', f'{directory}/driver.bin', *objects)
    with open(f'{ROOT}/{directory}/driver.map') as source:
        sections = re.findall(r'^Section: (\w+) .* load at (\w+), length (\w+)', source.read(), re.M)
    assert 'bss' in [name for name, _, _ in sections], 'no bss in the link map'
    for name, start, length in sections:
        limit = STACK - 0x100 if name == 'bss' else CASES
        assert int(start, 16) + int(length, 16) <= limit, f'section {name} ends beyond ${limit:04X}'
    with open(f'{ROOT}/{directory}/driver.bin', 'rb') as source:
        return source.read()


def with_cases(program, data):
    """The program with cases.bin added as one more segment at CASES"""
    assert len(data) <= MOST, 'cases.bin is too long'
    trailer = run_coco.segments(program)[1]
    header = b'\0' + len(data).to_bytes(2, 'big') + CASES.to_bytes(2, 'big')
    return program[:-len(trailer)] + header + data + trailer


def emulate(program, data, name, size=None):
    """Run the program with cases.bin in XRoar; return what comes out of the Becker port
    from the driver's first bytes on, or b'' without them. It is all there after size bytes,
    or without size, at the driver's DONE."""
    work = os.path.join(run.out, name)
    os.makedirs(work, exist_ok=True)
    with open(work + '/test.bin', 'wb') as target:
        target.write(with_cases(program, data))
    received = bytearray()
    with socket.socket() as server, open(work + '/xroar.log', 'wb') as log:
        server.bind(('127.0.0.1', 0))
        server.listen(1)
        server.settimeout(30)
        emulator = subprocess.Popen(
            [XROAR, '-c', '/dev/null', '-default-machine', 'coco3', '-ram', '512',
             '-machine-cart', 'becker', '-becker', '-becker-ip', '127.0.0.1',
             '-becker-port', str(server.getsockname()[1]), '-ui', 'null', '-ao', 'null',
             '-no-ratelimit', '-run', 'test.bin', '-timeout', '900'],
            cwd=work, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        deadline = time.monotonic() + 30
        try:
            connection = server.accept()[0]
            with connection:
                while True:
                    at = received.find(b'PF3!')
                    if at >= 0 and (len(received) >= at + size if size else
                                    received.endswith(b'DONE')):
                        break                   # the driver is in its last loop
                    connection.settimeout(max(deadline - time.monotonic(), 0.01))
                    piece = connection.recv(65536)
                    if not piece:
                        break
                    received += piece
        except socket.timeout:
            print(f'{name}: XRoar timed out (see {work}/xroar.log)')
        finally:
            if emulator.poll() is None:
                emulator.kill()             # it ignores SIGTERM
                emulator.wait()
    at = received.find(b'PF3!')
    return bytes(received[at:]) if at >= 0 else b''


def some_text(f, count, pool=None):
    if pool:
        return bytes(rnd.choice(pool) for _ in range(count))
    return bytes(rnd.randrange(1, 256) if rnd.random() < .05 else
                 f['first'] + rnd.randrange(f['count']) & 255 or 1 for _ in range(count))


def widest_glyphs(f):
    present = sorted(range(f['count']), key=f['w'].__getitem__)
    return [f['first'] + g & 255 or 1 for g in present[-12:]]


def geometry(f, w, i):
    """Clip rectangle, position and text of case i for a screen w pixels wide: the first ones
    are fixed kinds"""
    widest = widest_glyphs(f)
    edges = [x for x in (256, 512, 1024, w) if x <= w]
    b = rnd.choice([HEIGHT, 192, 200])
    l, r, t = 0, w, 0
    y = rnd.randrange(-f['h'] + 1, b)
    kind = i % 8
    if kind == 0:           # across the whole screen, from the left or before it
        x = rnd.choice([0, 1, 7, -rnd.randrange(1, 40), -rnd.randrange(400, 3000)])
        text = some_text(f, 300 if x > -100 else 700)
    elif kind == 1:         # clip edges at and next to 256, 512 and the right edge
        l, r = sorted(rnd.sample(sorted({e + d for e in [0] + edges
                                         for d in (-9, -8, -1, 0, 1, 8) if 0 <= e + d <= w}), 2))
        x = rnd.choice([l, l - rnd.randrange(0, 40), rnd.randrange(-20, max(1, l + 1))])
        text = some_text(f, 300)
    elif kind == 2:         # short text of the widest glyphs over an edge or the middle
        at = rnd.choice(edges + [0, w // 2])
        x = at - rnd.randrange(0, 60)
        text = some_text(f, rnd.randrange(1, 4), widest)
        y = rnd.randrange(0, HEIGHT - f['h'])
    elif kind == 3:         # a narrow window anywhere
        l = rnd.randrange(0, w)
        r = min(w, l + rnd.randrange(0, 20))
        x = l - rnd.randrange(0, 60)
        text = some_text(f, rnd.choice([2, 5, 20]))
        y = rnd.randrange(0, 180)
    else:                   # anything
        l, r = sorted(rnd.sample(range(w + 1), 2))
        t, b = sorted(rnd.sample(range(HEIGHT + 1), 2))
        if rnd.random() < .4:
            l, r, t, b = 0, w, 0, HEIGHT
        if rnd.random() < .2:
            r = w
        x = rnd.choice([0, 1, 7, 8, w - 1, w, rnd.randrange(-600, w + 20),
                        rnd.randrange(-40, w), rnd.randrange(-32, 0)])
        y = rnd.choice([rnd.randrange(-20, HEIGHT + 6), rnd.randrange(t - f['h'] + 1, b + 1),
                        HEIGHT - f['h'], HEIGHT - rnd.randrange(1, f['h'] + 1)])
        text = some_text(f, rnd.choice([0, 1, 2, 5, 20, 70, 300]))
    return [l, r, t, b, x, y, text]


def residue(f, w, i):
    """As geometry: each of the 8 pixels of a column as where the text starts, and as each
    side of the clip"""
    step, kind = i // 3, ('x', 'left', 'right')[i % 3]
    at = rnd.randrange(3, w // 8 - 3) * 8 + step
    if kind == 'right' and step % 3 == 0:
        at = w - 8 + step                           # the screen's last column
    elif kind == 'left' and step % 3 == 0:
        at = step                                   # and its first
    l, r, x = 0, w, at
    if kind == 'left':
        l, r, x = at, min(w, at + rnd.randrange(1, 70)), at - rnd.randrange(24)
    elif kind == 'right':
        l, r, x = max(0, at - rnd.randrange(70)), at + 1, at - rnd.randrange(24)
    text = some_text(f, 3, widest_glyphs(f)) if rnd.random() < .5 else \
        some_text(f, rnd.choice([2, 9]))
    return [l, r, 0, HEIGHT, x, rnd.randrange(0, HEIGHT - f['h']), text]


def make_cases(build_name, kind, n, fonts):
    """The cases of a batch: kind is a mode's number, or 'x' for switching between them.
    A case: (drawing mode, l, r, t, b, x, y, text, flags, colors, graphics, more, font)"""
    present = BUILDS[build_name][1]
    switching = kind == 'x'
    graphics, drawing, order, cases = min(present), 1, [], []        # as pf_init leaves them
    font, moved = 0, False
    for i in range(24 if n == 'r' else COUNT):
        flags, more = 0, 0
        want = graphics
        if switching:
            if not order:
                order = rnd.sample(range(5), 5)
            want = order.pop()                      # a library without it ignores that
            flags |= NEWG
        elif i == 0 and (kind != graphics or rnd.random() < .5) or i and rnd.random() < .12:
            want, flags = kind, NEWG
        if i and rnd.random() < .08:                # a number that is ignored
            want, flags = rnd.choice([5, 6, 77, 128, 255]), NEWG
        if flags & NEWG and want in present:
            graphics = want
        w = width_of(graphics)
        if switching and i:
            keep = rnd.random() < .6
            flags |= NOCLIP if keep else 0
            if rnd.random() < .5:
                font = rnd.randrange(len(fonts))
                flags |= REFONT
        elif switching or rnd.random() < .2:
            flags |= REFONT
        if not switching and i and rnd.random() < .15:
            flags |= NOCLIP
        f = fonts[font]
        if n == 'r':
            place = residue(f, w, i)
            flags &= ~NOCLIP
        else:
            # switching takes the kinds with shorter texts, more often than not
            place = geometry(f, w, rnd.choice([2, 4, 5, 6, 7]) if switching else i)
        mode = i % 5 if i % 8 == 0 and not switching else rnd.randrange(5)
        if i and rnd.random() < (.6 if switching else .2):
            mode = drawing
        if mode == drawing and rnd.random() < .8:
            flags |= SAME
        drawing = mode
        if i >= (1 if switching else 3):        # the first ones are in the default colors
            chance = [0, 0, 0, BEFORE, AFTER] if switching else [0, BEFORE, BEFORE, AFTER, AFTER]
            flags |= rnd.choice(chance)
        flags |= FROMC if build_name != 'plain' and rnd.random() < .3 else 0
        if i and rnd.random() < .06:
            more |= BACK if moved else MOVE
            moved = not moved
        if i and rnd.random() < (.6 if switching else .15):
            more |= KEEP
        cases.append((mode, *place, flags, rnd.randrange(256), want, more, font))
    return cases


def serialise(cases, fonts, probe):
    """cases.bin: count, whether to try the graphics modes, the address of 4 fonts, the cases,
    then the fonts in column order."""
    word = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
    body = b''.join(bytes([m & 7, m >> 3, flags, colors, graphics, more, font]) + word(l) +
                    word(r) + bytes([t, b]) + word(x) + word(y) + text + b'\0'
                    for m, l, r, t, b, x, y, text, flags, colors, graphics, more, font in cases)
    at, addresses = CASES + 10 + len(body), b''
    for i in range(4):
        addresses += word(at)
        at += len(fonts[i]) if i < len(fonts) else 0
    return bytes([len(cases), probe]) + addresses + body + b''.join(fonts)


def make_batch(job):
    """Fonts, cases and cases.bin of a batch; batch 'r' has the residue cases"""
    build_name, kind, n, styling = job
    number = BATCHES if n == 'r' else n
    rnd.seed(run.SEED * 1000000 + list(BUILDS).index(build_name) * 100000 +
             (5 if kind == 'x' else kind) * 1000 + number + 100 * styling)
    order = run.random.Random(run.SEED + (5 if kind == 'x' else kind)).sample(range(1, 17), 16)
    if kind == 'x':
        fonts = [run.font(rnd.randrange(1, 17), 65, 40, rnd.random() < .5) for _ in range(3)]
    else:
        fonts = [run.font(order[(number + (BATCHES + 1 if styling else 0)) % 16],
                          rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]),
                          bool(number & 1) or n == 'r')]
    data = [columns(bytes(run.font_bytes(f))) for f in fonts]
    probe = build_name != 'plain' and number & 1
    cases = make_cases(build_name, kind, n, fonts)
    while len(serialise(cases, data, probe)) > MOST:    # shorten the longest text
        i = max(range(len(cases)), key=lambda i: len(cases[i][7]))
        cases[i] = cases[i][:7] + (cases[i][7][:len(cases[i][7]) * 7 // 8],) + cases[i][8:]
    if styling:
        cases = run.restyle(cases)      # the same size
        style = 0
        for i, case in enumerate(cases):
            if case[11] & KEEP:         # the model needs the style that stays
                cases[i] = (case[0] & 7 | style << 3,) + case[1:]
            style = cases[i][0] >> 3
    return fonts, cases, probe, serialise(cases, data, probe)


def model(case, f, memory, stride, bits, ink, paper, screen):
    """Draw one case into memory, the region around the screen, a pixel at a time. A pixel
    has bits bits, the leftmost in the top ones; ink and paper are the colors."""
    mode, l, r, t, b, x, y, text = case
    if mode >> 3:
        f, text, pad = run.styled(f, text, x, mode >> 3, y)
        mode &= 7
        y -= pad
    rows = range(max(0, t - y), min(f['h'], b - y))
    if l >= r or not rows:
        return
    most = (1 << bits) - 1
    for c in text:
        g = c - f['first']
        if not 0 <= g < f['count']:
            continue
        w = f['w'][g]
        for i in range(max(0, l - x), min(w, r - x)):
            column, shift = divmod((x + i) * bits, 8)
            shift = 8 - bits - shift
            for row in rows:
                at = screen + (y + row) * stride + column
                was = memory[at] >> shift & most
                if f['rows'][row][g] >> (w - 1 - i) & 1:    # OR, COPY, INVERT, XOR, ERASE
                    new = (ink, ink, paper, was ^ ink ^ paper, paper)[mode]
                else:
                    new = (was, paper, ink, was, was)[mode]
                memory[at] = memory[at] & ~(most << shift) | new << shift
        x += w
        if x >= r:
            break


def check(build_name, cases, fonts, probe, output):
    """Return ([(case number, what differs)], [other failures])"""
    present = BUILDS[build_name][1]

    def fail(what):
        return [(index, what) for index in range(len(cases))], [what]

    other, at = [], 4
    graphics = min(present)
    for number in (None,) + (PROBES if probe else ()):
        if number in present:
            graphics = number
        if at + 2 * len(LINES) > len(output):
            return fail(f'nothing from the driver ({len(output)} bytes)')
        for line in LINES:
            got = int.from_bytes(output[at:at + 2], 'big')
            at += 2
            want = SCREEN + line * GRAPHICS[graphics][0]
            if got != want:
                other.append(f'pf_line({line}) is ${got:04X}, want ${want:04X}, after '
                             f'pf_set_graphics({number})')
    # as pf_init leaves things
    bad, colors, graphics, moved = [], DEFAULT_COLORS, min(present), 0
    clip = 0, width_of(graphics), 0, 192
    for index, case in enumerate(cases):
        mode, l, r, t, b, x, y, text, flags, new_colors, want_graphics, more, font = case
        got = bytearray(PATTERN)
        while True:
            if at + 2 > len(output):
                return fail(f'the output ends in case {index}')
            start = int.from_bytes(output[at:at + 2], 'big')
            at += 2
            if not start:
                break
            if not REGION <= start <= REGEND - 32 or at + 32 > len(output):
                return fail(f'garbled output in case {index}')
            got[start - REGION:start - REGION + 32] = output[at:at + 32]
            at += 32
        width = int.from_bytes(output[at:at + 2], 'little')
        at += 2
        if flags & NEWG and want_graphics in present:
            graphics, colors = want_graphics, DEFAULT_COLORS
            clip = 0, width_of(graphics), 0, 192
        if flags & (BEFORE | AFTER):
            colors = new_colors
        moved = MOVED if more & MOVE else 0 if more & BACK else moved
        if not flags & NOCLIP:
            clip = (l, r, t, b) if l < r else (l, r, 0, 0)
        stride, bits = GRAPHICS[graphics]
        most = (1 << bits) - 1
        ink, paper = (colors >> 4 & most, colors & most) if bits > 1 else (1, 0)
        f = fonts[font]
        want = bytearray(PATTERN)
        model((mode, *clip, x, y, text), f, want, stride, bits, ink, paper, MARGIN + moved)
        wrong = [] if got == want else [i for i in range(len(want)) if got[i] != want[i]]
        expected = run_msx.width(case, f)
        what = None
        if wrong:
            first = wrong[0]
            pixel = (8 - (got[first] ^ want[first]).bit_length()) // bits
            shift = 8 - bits * (pixel + 1)
            offset = first - MARGIN - moved
            py, column = divmod(offset, stride)
            where = f'pixel x={column * 8 // bits + pixel} y={py}' if 0 <= py < HEIGHT else \
                    f'outside the screen at offset {offset},'
            what = (f'{where} is {got[first] >> shift & most}, want {want[first] >> shift & most}, '
                    f'{len(wrong)} bytes differ')
        elif width != expected:
            what = f'width {width}, want {expected}'
        if what:
            style = f' style {mode >> 3},' if mode >> 3 else ''
            bad.append((index, f'{NAMES[graphics]}, mode {mode & 7},{style} clip {clip}, '
                        f'x,y {x},{y}, {len(text)} chars, colors {ink},{paper}, flags {flags}, '
                        f'more {more}, height {f["h"]}: {what}'))
    if output[at:] != b'DONE':
        other.append('no DONE after the last case')
    return bad, other


def verify(key, fonts, cases, probe, output):
    build_name, kind, n, styling = key
    bad, other = check(build_name, cases, fonts, probe, output)
    name = 'switching' if kind == 'x' else NAMES[kind]
    label = f'{build_name}, {name}, batch {"s" if styling else ""}{n}'
    lines = [f'FAIL {label}: {what}' for what in other[:3]]
    lines += [f'FAIL {label} case {index}: {what}' for index, what in bad[:3]]
    return len(cases), len(bad) + bool(other and not bad), lines


def timing(builds, styling=False):
    """The same texts, fonts and position as in run_coco.py, in each mode of the library with
    all of them, and in the plain library"""
    text = b'It was the best of times, it was the worst of times, it was'
    usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]
    done = {}

    def font(height, widths):
        rnd.seed(5)
        face = run.font(height, 32, 96)
        face['w'] = widths
        face['rows'] = [[rnd.getrandbits(width) for width in widths] for _ in range(height)]
        return face

    def cycles(build_name, graphics, operation, drawing, string, face):
        """Cycles a call, with the driver's loop around it"""
        flags = NEWG if build_name != 'plain' else 0
        case = (drawing, 0, width_of(graphics), 0, 192, 3, 8, string, flags, DEFAULT_COLORS,
                graphics, operation << 4, 0)
        data = bytearray(serialise([case], [columns(bytes(run.font_bytes(face)))], 0))
        data[0] = 0                     # a count of 0: a timing run
        key = build_name, bytes(data)
        if key not in done:
            size = 4 + 2 * len(LINES) + 3
            output = emulate(builds[build_name], key[1],
                             f'coco3-time-{build_name}' + ('-s' if styling else ''), size)
            assert len(output) == size, 'timing: nothing from the driver'
            calls = int.from_bytes(output[-3:], 'big')
            assert calls, 'timing: nothing was called'
            done[key] = FIELDS * FIELD / calls
        return done[key]

    def per_character(column, drawing, string, face):
        build_name, graphics = column
        width = run_msx.width((drawing, 0, 0, 0, 0, 0, 0, string), face)
        assert 3 + width <= width_of(graphics), f'the text is {width} pixels wide'
        # an empty string takes the same in every mode of drawing
        empty = cycles(build_name, graphics, DRAW, 1 | drawing & ~7, b'', face)
        return (cycles(build_name, graphics, DRAW, drawing, string, face) - empty) / len(string)

    columns_ = ([] if CHOSEN and 0 not in CHOSEN else [('plain', 0)]) + \
        [('all', g) for g in CHOSEN or range(5)]
    heading = ['plain 0' if b == 'plain' else f'all {g}' for b, g in columns_]
    print(('Cycles a character' + (', styled' if styling else '')).ljust(34) +
          ''.join(f'{h:>9}' for h in heading))

    def row(what, values):
        print(what.ljust(34) + ''.join(' ' * 9 if v is None else f'{v:9.0f}' for v in values),
              flush=True)

    narrow = font(9, [usual[i % 16] for i in range(96)])
    if styling:
        row('bold+italic, 9 rows, 36 chars',
            [per_character(c, 1 | 3 << 3, text[:36], narrow) for c in columns_])
        return
    rows = [(name, mode, text[:46], narrow) for mode, name in
            enumerate(['OR', 'COPY', 'INVERT', 'XOR', 'ERASE'])]
    rows = [(f'{name}, 9 rows, 46 chars', *rest) for name, *rest in rows]
    rows += [(f'COPY, {h} rows, 46 chars', 1, text[:46], font(h, narrow['w'])) for h in (8, 11, 16)]
    rows += [('COPY, 12 wide, 9 rows, 20 chars', 1, text[:20], font(9, [12] * 96))]
    results = {}
    for what, drawing, string, face in rows:
        results[what] = [per_character(c, drawing, string, face) for c in columns_]
        row(what, results[what])
    for clock, speed in zip(CLOCKS, ('1.79', '0.89')):
        row(f'COPY, 9 rows: a second at {speed} MHz',
            [clock / v for v in results['COPY, 9 rows, 46 chars']])
    for what, operation in (('pf_set_colors', COLORS), ('pf_set_graphics', SWITCH),
                            ('pf_init', INIT)):
        values = []
        for build_name, graphics in columns_:
            if (operation == COLORS and GRAPHICS[graphics][1] == 1 or
                    operation == SWITCH and build_name == 'plain'):
                values.append(None)
            else:
                values.append(cycles(build_name, graphics, operation, 1, b'', narrow) -
                              cycles(build_name, graphics, NOTHING, 1, b'', narrow))
        row(what + ', cycles a call', values)


def drawings(pool, program, build_name, jobs, label, styling):
    """Run the batches, (kind, n); return True if all drawings match"""
    results = []
    for kind, n in jobs:        # one XRoar at a time; only the models run side by side
        key = build_name, kind, n, styling
        fonts, cases, probe, data = make_batch(key)
        output = emulate(program, data, f'coco3-{build_name}-{kind}-{"s" if styling else ""}{n}')
        results.append(pool.apply_async(verify, (key, fonts, cases, probe, output)))
        if not output.endswith(b'DONE'):    # it hung or crashed: the others would too
            break
    results = [result.get() for result in results]
    for result in results:
        for line in result[2]:
            print(line)
    total, wrong = (sum(result[i] for result in results) for i in range(2))
    kind = 'styled' if styling else 'random'
    print(f'{label}: {total - wrong} of {total} {kind} drawings match the model', flush=True)
    return not wrong


def main():
    good = True
    with Pool(4) as pool:
        for styling in (True,) if run.STYLED_ONLY else (False, True):
            program = assemble('all', styling)
            count = STYLED_BATCHES if styling else BATCHES
            for g in CHOSEN or range(5):
                jobs = [(g, n) for n in range(count)] + ([] if styling else [(g, 'r')])
                good = drawings(pool, program, 'all', jobs, NAMES[g], styling) and good
            if not CHOSEN:
                jobs = [('x', n) for n in range(STYLED_SWITCHES if styling else SWITCHES)]
                good = drawings(pool, program, 'all', jobs, 'switching', styling) and good
        if not CHOSEN and not run.STYLED_ONLY:
            for build_name in 'hscreen2', 'pmode4+hscreen3':
                jobs = [(g, 1) for g in BUILDS[build_name][1]] + [('x', 0), ('x', 1)]
                good = drawings(pool, assemble(build_name), build_name, jobs,
                                f'only {build_name}', False) and good
    if good:
        if not run.STYLED_ONLY:
            timing({name: assemble(name) for name in ('plain', 'all')})
        timing({name: assemble(name, True) for name in ('plain', 'all')}, True)
    sys.exit(not good)


if __name__ == '__main__':
    main()
