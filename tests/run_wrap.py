#!/usr/bin/env python3
"""Wrap random texts with pf_wrap and pf_wrap_styled and compare every line with a plain
model; draw boxes of them with pf_draw_box and pf_draw_box_styled and compare the screen; then
time wrapping on the Atari. Usage: run_wrap.py [--mads] [--tables=K]
[seed] [target ...]   (--tables: PF_TABLES on the Atari, C64,
Spectrum and CoCo: 4, 2 or 0; the CoCo has only all or 0)
The targets are atari, apple2, c64, zx and coco; all but coco (it needs XRoar) by default.
Boxes are drawn on atari, zx and coco. With --mads, only the atari version for MADS."""
import os
import re
import shutil
import subprocess
import sys
from multiprocessing import Pool

OPTIONS = [argument for argument in sys.argv[1:]   # for run.py too
           if argument == '--mads' or argument.startswith('--tables=')]
ARGUMENTS = [argument for argument in sys.argv[1:] if argument not in OPTIONS]
sys.argv[1:] = OPTIONS          # run.py takes its seed from there, and knows no targets

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # font(), font_bytes(), styled(); run.rnd is our generator
import run_apple2               # random_font()
import run_coco                 # emulate(), segments(), address()
import run_msx                  # model()
import run_zx                   # ticks(), address()
from pf7 import pack
from pfcol import columns

TARGETS = 'atari', 'apple2', 'c64', 'zx', 'coco'
BOX_TARGETS = 'atari', 'zx', 'coco'
NEWLINE = dict(atari=0x9B, apple2=13, c64=13, zx=10, coco=10)
SPACE = 32
PLAIN = 0x80                    # in a case's style byte: the function without _styled
DONE = 0xFFFF                   # the offset when the function returned 0
GUARD = 0xA5
BATCHES, CASES, COCO_BATCHES = 6, 40, 2
BOX_BATCHES, BOXES, BOX_SIZE = 4, 25, 128
MOST = dict(atari=0x6000, apple2=0x6000, c64=0x6000, zx=run_zx.MOST, coco=run_coco.MOST)
BOX_MOST = dict(MOST, atari=0x4000)
WIDTH = dict(atari=320, zx=256, coco=256)
HEIGHT = 192
SCREEN = dict(atari=7680, zx=6912, coco=6144)
ADDRESS = dict(atari=lambda px, py: py * 40 + (px >> 3), zx=run_zx.address,
               coco=run_coco.address)
CORE = dict(atari='cc65', apple2='cc65', c64='cc65', zx='z88dk', coco='cmoc')
SOURCES = 'propfont', 'pf_style', 'pf_wrap', 'pf_wrap_styled'
BOX_SOURCES = SOURCES + ('pf_box', 'pf_box_styled')
OUT = run.out
CLOCK = 1789773                 # Hz, NTSC Atari, screen off
rnd = run.rnd


# The model

def margins(style, height):
    """What a style adds: (to each character, lean + lead taken from the width)"""
    bold = 1 if style & run.BOLD else 0
    lead = 1 if style & run.OUTLINE else 0
    pad = lead if height <= 14 else 0
    lean = (height - 1 + pad) // 3 if style & run.ITALIC else 0
    return bold + lead, lean + lead


def advance(font, char, style):
    """The width of a character; 0 if it isn't in the font"""
    glyph = char - font['first']
    width = font['w'][glyph] if 0 <= glyph < font['count'] else 0
    return width + margins(style, font['h'])[0] if width else 0


def model(font, text, size, width, style, newline):
    """The calls for one case: [(offset of the rest or DONE, line)]"""
    if style & PLAIN:
        style = 0
    width = max(0, width - margins(style, font['h'])[1])
    calls, start = [], 0
    while start < len(text):
        end, total = start, 0
        while end < len(text) and text[end] != newline and end - start < size - 1:
            total += advance(font, text[end], style)
            if text[end] != SPACE and total > width and end > start:
                break
            end += 1
        rest = end
        if end == len(text) or text[end] == newline:        # the line simply ends
            line = text[start:end]
            rest += end < len(text)
        else:                                               # text[end] doesn't go in
            space = end if text[end] == SPACE else text.rfind(bytes([SPACE]), start, end)
            if space < 0:
                line = text[start:end]
            else:
                first = space
                while first > start and text[first - 1] == SPACE:
                    first -= 1
                line = text[start:first]
                rest = space
                while rest < len(text) and text[rest] == SPACE:
                    rest += 1
                if rest < len(text) and text[rest] == newline:
                    rest += 1
        calls.append((rest, line.rstrip(b' ')))
        start = rest
    return calls + [(DONE, b'')]


def properties(font, text, size, width, style, newline, calls):
    """What is true of any wrapping, without the model; return (call, complaint) or None"""
    style = 0 if style & PLAIN else style
    start = 0
    for call, (rest, line) in enumerate(calls[:-1]):
        piece = text[start:rest]
        if not start < rest <= len(text):
            return call, f'the rest goes from {start} to {rest}'
        if not piece.startswith(line) or set(piece[len(line):]) - {SPACE, newline}:
            return call, f'{line!r} and what is skipped are not {piece!r}'
        if len(line) > size - 1:
            return call, f'{len(line)} characters in a buffer of {size}'
        if line.startswith(b' ') and start and text[start - 1] != newline:
            return call, f'{line!r} starts with a space'
        if len(line) > 1:
            across = run.styled(font, line, 0, style & 63)[0]['w'][0]
            if across > width:
                return call, f'{line!r} is {across} wide, more than {width}'
        start = rest
    if start != len(text) or calls[-1] != (DONE, b''):
        return len(calls) - 1, f'ends at {start} of {len(text)} with {calls[-1]}'
    return None


def initial(target):
    """The pattern the screen starts with"""
    return bytearray((at * 37 + (at >> 8) * 11 + 5) & 255 for at in range(SCREEN[target]))


def draw_box(target, font, case, screen):
    """Draw a box into screen; return (offset of the rest or DONE, lines drawn)"""
    mode, x, y, width, height, spacing, style, text = case
    lines = model(font, text, BOX_SIZE, width, style, NEWLINE[target])[:-1]
    start, left, drawn = 0, height, 0
    for rest, line in lines:
        if left < font['h']:
            return start, drawn
        look = mode | (0 if style & PLAIN else style & 63) << 3
        run_msx.model((look, 0, WIDTH[target], 0, HEIGHT, x, y, line), font, screen,
                      ADDRESS[target])
        step = spacing or font['h']
        y, left, drawn, start = y + step, max(0, left - step), drawn + 1, rest
    return DONE, drawn


# Random cases

def random_text(font, newline, longest):
    """Words, spaces and newlines, with some characters that aren't in the font"""
    if rnd.random() < .05:
        return b''
    special = 0, SPACE, newline
    inside = [char for char in range(font['first'], min(256, font['first'] + font['count']))
              if char not in special]
    outside = [char for char in range(1, 256) if char not in special and char not in inside]
    spaces = rnd.random() >= .1
    length = rnd.randrange(longest + 1)
    text = bytearray(b' ' * rnd.randrange(1, 4) if rnd.random() < .2 else b'')
    while len(text) < length:
        text += bytes(rnd.choice(outside if rnd.random() < .05 else inside)
                      for _ in range(rnd.randrange(16)))
        if rnd.random() < .1:
            if spaces and rnd.random() < .3:
                text += b' ' * rnd.randrange(1, 4)
            text += bytes([newline]) * (rnd.randrange(2, 4) if rnd.random() < .2 else 1)
            if spaces and rnd.random() < .2:
                text += b' ' * rnd.randrange(1, 4)
        elif spaces:
            text += b' ' * rnd.choice([1, 1, 1, 1, 1, 1, 2, 3])
    del text[longest:]
    if spaces and rnd.random() < .2:
        text += b' ' * rnd.randrange(1, 4)
    return bytes(text)


def random_style():
    return rnd.randrange(64) | (PLAIN if rnd.random() < .5 else 0)


def random_case(target, font, longest):
    """(size, width, style, text)"""
    newline, style = NEWLINE[target], random_style()
    text = random_text(font, newline, longest)
    size = rnd.randrange(40, 256) if rnd.random() < .75 else rnd.choice(
        [2, 3, rnd.randrange(2, 40)])
    width = rnd.randrange(60, 321) if rnd.random() < .7 else rnd.choice(
        [rnd.randrange(401), rnd.randrange(401), rnd.randrange(21), rnd.randrange(401, 65536)])
    if text and rnd.random() < .25:     # just about as wide as some first characters of a line
        used = 0 if style & PLAIN else style
        start = rnd.choice([0, text.find(newline) + 1])
        piece = text[start:start + rnd.randrange(1, 60)]
        width = sum(advance(font, char, used) for char in piece)
        width = max(0, width + margins(used, font['h'])[1] + rnd.choice([-1, 0, 0, 1]))
    return size, width, style, text


def random_box(target, font, longest):
    """(mode, x, y, width, height, spacing, style, text)"""
    across, tall = WIDTH[target], font['h']
    width = rnd.randrange(40, across + 1) if rnd.random() < .9 else rnd.randrange(40)
    height = rnd.choice([rnd.randrange(191), rnd.randrange(60, 191), rnd.randrange(tall * 2)])
    x = rnd.randrange(max(1, across - width))
    y = rnd.randrange(max(1, HEIGHT - height))
    if rnd.random() < .15:              # off the left or right edge
        x = rnd.choice([rnd.randrange(-80, 0), rnd.randrange(across - width, across + 8)])
    if rnd.random() < .15:              # off the top or bottom
        y = rnd.choice([rnd.randrange(-40, 0), rnd.randrange(HEIGHT - height, HEIGHT + 8)])
    spacing = rnd.choice([0, 0, tall + rnd.randrange(5), tall + rnd.randrange(5),
                          rnd.randrange(1, tall + 1)])
    return (rnd.randrange(5), x, y, width, height, spacing, random_style(),
            random_text(font, NEWLINE[target], longest))


def case_bytes(case):
    size, width, style, text = case
    return bytes([size, width & 255, width >> 8, style]) + text + b'\0'


def box_bytes(case):
    mode, x, y, width, height, spacing, style, text = case
    words = b''.join((value & 0xFFFF).to_bytes(2, 'little') for value in (x, y, width))
    return bytes([mode]) + words + bytes([height, spacing, style]) + text + b'\0'


def make_batch(target, batch, seed, box=False, pitch=0):
    """pitch: the width of all glyphs, for pf_set_fixed, or 0. Returns a font for the model, its bytes for the machine, and the cases"""
    number = TARGETS.index(target) * BATCHES + batch
    rnd.seed(seed * 1000 + number + 500 * box + 250 * bool(pitch))
    height = run.styled_heights(number, 1)[0]
    first, count, wide = rnd.choice([1, 32]), rnd.choice([40, 96, 191]), bool(batch & 1)
    if pitch and target != 'apple2':
        font = run.fixed_font(height, first, pitch)
        data = bytes(run.font_bytes(font))
        if target in ('zx', 'coco'):
            data = columns(data)
    elif target == 'apple2':
        face = run_apple2.random_font(height, first, count, wide)
        if pitch:
            count = 96
            face = height, first, height - 1, [[[1] * pitch] * height] * count
        data = bytes(pack(*face))
        widths = [len(glyph[0]) for glyph in face[3]]
        font = dict(h=height, first=first, count=count, w=widths,
                    rows=[[0] * count for _ in range(height)])
    else:
        font = run.font(height, first, count, wide)
        data = bytes(run.font_bytes(font))
        if target in ('zx', 'coco'):
            data = columns(data)
    longest = 200 if target == 'coco' else 400
    generate, encode, most = ((random_box, box_bytes, BOX_MOST) if box else
                              (random_case, case_bytes, MOST))
    cases = [generate(target, font, longest) for _ in range(BOXES if box else CASES)]
    if pitch:
        cases = [case[:-1] + (bytes(char for char in case[-1] if char in (SPACE, NEWLINE[target])
                                    or run.inside(font, [char])),) for case in cases]
    while 3 + len(data) + sum(len(encode(case)) for case in cases) > most[target]:
        index = max(range(len(cases)), key=lambda index: len(cases[index][-1]))
        text = cases[index][-1]
        if len(text) > 20:
            cases[index] = cases[index][:-1] + (text[:len(text) * 3 // 4],)
        else:
            cases.pop()
    return font, data, cases


# Building and running

def binary(records, data, base):
    """cases.bin: the font's address, the number of cases, the cases, the font"""
    body = b''.join(records)
    address = base + 3 + len(body)
    return address.to_bytes(2, 'little') + bytes([len(records)]) + body + data


def core_sources(target, box):
    suffix = '.s' if CORE[target] == 'cc65' else '.asm'
    return [f'src/{CORE[target]}/{source}{suffix}'
            for source in (BOX_SOURCES if box else SOURCES)]


def build_6502(target, records, data, name, box=False, *defines, fixed=False):
    """Build the driver with these cases; return the program's path"""
    def lines(values):
        return [' .byte ' + ','.join(map(str, values[at:at + 32]))
                for at in range(0, len(values), 32)]
    work = os.path.join(OUT, name)
    os.makedirs(work, exist_ok=True)
    source = ['cases:', ' .addr font', f' .byte {len(records)}']
    for record_bytes in records:
        source += lines(record_bytes)
    source += ['font:'] + lines(data)
    with open(work + '/cases.inc', 'w') as target_file:
        target_file.write('\n'.join(source) + '\n')
    macro = dict(atari='__ATARI__', apple2='__APPLE2__', c64='__C64__')[target]
    if target != 'apple2':
        defines += ('PF_TABLES=' + run.TABLES,)
    defines = (macro + '=1',) + (('BOX=1',) if box else ()) + defines
    defines += ('FIXED=1',) if fixed else ()
    options = [option for define in defines for option in ('--asm-define', define)]
    sources = [HERE + '/wrap_driver.s']
    sources += run.library(work, *(source[4:-2] for source in core_sources(target, box)))
    subprocess.run(['cl65', '-t', 'sim6502', '-o', work + '/test', '--asm-include-dir', work,
                    '--asm-include-dir', ROOT + '/src/cc65', '--obj-path', work]
                   + options + sources, check=True, cwd=work)
    return work + '/test'


def build_zx(box, fixed=False):
    """Build the Spectrum driver once; return the program and the address of all_done"""
    work = os.path.join(OUT, ('box-zx' if box else 'wrap-zx') + ('-fixed' if fixed else ''))
    os.makedirs(work, exist_ok=True)
    for old in 'app.bin', 'app.map':
        if os.path.exists(f'{work}/{old}'):
            os.remove(f'{work}/{old}')
    sources = [HERE + '/wrap_driver.asm']
    sources += [f'{ROOT}/{source}' for source in core_sources('zx', box)]
    subprocess.run(['z88dk-z80asm', '-b', '-m', f'-r=0x{run_zx.ORG:04X}', '-D__SPECTRUM__',
                    '-DPF_TABLES=' + run.TABLES,
                    *(['-DBOX'] if box else []), *(['-DFIXED'] if fixed else []),
                    f'-I{ROOT}/src/z88dk', '-O.', '-o=app.bin']
                   + sources, cwd=work, check=True)
    with open(work + '/app.bin', 'rb') as source:
        program = source.read()
    assert len(program) <= run_zx.BASE - run_zx.ORG, 'the program runs into cases.bin'
    with open(work + '/app.map') as source:
        done = re.search(r'^all_done\s*=\s*\$([0-9A-F]+)', source.read(), re.M)[1]
    return program, done


def build_coco(box, fixed=False):
    """As run_coco.assemble(), with this driver; return the program.
    Paths are relative to ROOT, the only directory the defoogi container sees."""
    tool = [] if shutil.which('lwasm') else ['defoogi']
    directory = os.path.relpath(OUT, ROOT) + ('/box-coco' if box else '/wrap-coco')
    directory += '-fixed' if fixed else ''

    def build(*command):
        subprocess.run(tool + list(command), cwd=ROOT, check=True)

    os.makedirs(os.path.join(ROOT, directory), exist_ok=True)
    if os.path.exists(f'{ROOT}/{directory}/driver.bin'):
        os.remove(f'{ROOT}/{directory}/driver.bin')
    objects = []
    for source in ['tests/coco_wrap_driver.asm'] + core_sources('coco', box):
        objects.append(f'{directory}/{os.path.splitext(os.path.basename(source))[0]}.o')
        build('lwasm', '--format=obj', '--pragma=forwardrefmax', '-Isrc/cmoc',
              *(['-DBOX=1'] if box else []), *(['-DSETFIXED=1'] if fixed else []),
              *run_coco.TABLES, '-o', objects[-1], source)
    with open(f'{ROOT}/{directory}/test.link', 'w') as target:
        target.write(run_coco.LINK_SCRIPT)
    build('lwlink', '--format=decb', f'--script={directory}/test.link',
          '-o', f'{directory}/driver.bin', *objects)
    with open(f'{ROOT}/{directory}/driver.bin', 'rb') as source:
        program = source.read()
    for start, data in run_coco.segments(program)[0]:
        assert start + len(data) <= run_coco.BASE, 'the program runs into cases.bin'
    return program


def execute(target, built, records, data, name, box, fixed=False):
    """Run a batch; return what the driver writes"""
    if target == 'zx':
        program, done = built
        output = run_zx.ticks(program, binary(records, data, run_zx.BASE), name,
                              '-end', done, '-iochar', '85')
        return re.sub(rb'\d+\n\Z', b'', output)             # less the cycle count
    if target == 'coco':
        return run_coco.emulate(built, binary(records, data, run_coco.BASE), name)
    program = build_6502(target, records, data, name, box, fixed=fixed)
    return subprocess.run(['sim65', '-x', '2000000000', program],
                          capture_output=True, timeout=300).stdout


# Checking

def record(rest, line, guard=GUARD):
    return rest.to_bytes(2, 'little') + line + bytes([0, guard])


def skipped(output, expected):
    """How many bytes come before the CoCo driver's own (HDB-DOS sends some at boot)"""
    if output.endswith(expected):
        return len(output) - len(expected)

    def alike(start):
        pairs = zip(output[start:], expected)
        return next((at for at, (a, b) in enumerate(pairs) if a != b),
                    min(len(output) - start, len(expected)))
    return max(range(32), key=alike)


def parse(output, at, text):
    """One case's calls from output[at:]: [(rest, line, guard)] and where they end.
    The list stops short if the output does, or if the calls never come to an end."""
    calls = []
    while len(calls) < len(text) + 2:
        end = output.find(0, at + 2)
        if at + 2 > len(output) or end < 0 or end + 1 >= len(output):
            return calls, len(output)
        rest = int.from_bytes(output[at:at + 2], 'little')
        calls.append((rest, output[at + 2:end], output[end + 1]))
        at = end + 2
        if rest == DONE:
            return calls, at
    return calls, len(output)


def describe(call):
    if call is None:
        return 'nothing'
    rest, line, *guard = call
    shown = repr(line) if len(line) <= 60 else f'{line[:25]!r}...{line[-25:]!r} ({len(line)})'
    bad_guard = f' guard ${guard[0]:02X}' if guard and guard[0] != GUARD else ''
    return f"rest {'none' if rest == DONE else rest} {shown}{bad_guard}"


def kind_of(style):
    return f"{'plain' if style & PLAIN else 'styled'} style {style & 63}"


def check(target, font, cases, output):
    """Return [(case number, what is wrong)] for wrapped texts"""
    newline = NEWLINE[target]
    wanted = [model(font, text, size, width, style, newline)
              for size, width, style, text in cases]
    at = 0
    if target == 'coco':
        at = skipped(output, b''.join(record(*call) for calls in wanted for call in calls))
    bad = []
    for index, ((size, width, style, text), want) in enumerate(zip(cases, wanted)):
        got, at = parse(output, at, text)
        heading = f'size {size} width {width} {kind_of(style)}'
        expected = [(rest, line, GUARD) for rest, line in want]
        if got != expected:
            call = next((n for n, (a, b) in enumerate(zip(got, expected)) if a != b),
                        min(len(got), len(expected)))
            one = expected[call] if call < len(expected) else None
            other = got[call] if call < len(got) else None
            bad.append((index, f'{heading} call {call}: expected {describe(one)}, '
                               f'got {describe(other)}'))
            continue
        complaint = properties(font, text, size, width, style, newline,
                               [call[:2] for call in got])
        if complaint:
            bad.append((index, f'{heading} call {complaint[0]}: {complaint[1]}'))
    if at < len(output) and not bad:
        bad.append((len(cases) - 1, f'{len(output) - at} bytes too many at the end'))
    return bad


def expected_boxes(target, font, cases):
    """What a driver that does right writes for each box"""
    screen, records = initial(target), []
    for case in cases:
        rest, drawn = draw_box(target, font, case, screen)
        records.append(rest.to_bytes(2, 'little') + bytes([drawn]) + screen)
    return records


def check_boxes(target, font, cases, output):
    """Return [(case number, what is wrong)]. Carries on from the actual screen."""
    screen, bad, size = initial(target), [], SCREEN[target] + 3
    at = 0
    if target == 'coco':
        at = skipped(output, b''.join(expected_boxes(target, font, cases)))
    for index, case in enumerate(cases):
        got = output[at + index * size:at + (index + 1) * size]
        rest, drawn = draw_box(target, font, case, screen)
        want = rest.to_bytes(2, 'little') + bytes([drawn]) + screen
        if got == want:
            continue
        mode, x, y, width, height, spacing, style, text = case
        heading = (f'mode {mode} x {x} y {y} width {width} height {height} spacing {spacing} '
                   f'{kind_of(style)}, {len(text)} characters')
        if len(got) != size:
            bad.append((index, f'{heading}: no dump'))
            continue
        if got[:3] != want[:3]:
            what = (f'rest {int.from_bytes(got[:2], "little")} and {got[2]} lines, '
                    f'want {rest} and {drawn}')
        else:
            wrong = [n for n in range(size - 3) if got[n + 3] != want[n + 3]]
            what = (f'{len(wrong)} screen bytes differ, the first at {wrong[0]}: '
                    f'${got[wrong[0] + 3]:02X}, want ${want[wrong[0] + 3]:02X}')
        bad.append((index, f'{heading}: {what}'))
        screen = bytearray(got[3:])
    if len(output) > at + len(cases) * size and not bad:
        bad.append((len(cases) - 1, 'too many bytes at the end'))
    return bad


def random_batch(job):
    target, batch, seed, built, box, pitch = job
    font, data, cases = make_batch(target, batch, seed, box, pitch)
    name = f"{'box' if box else 'wrap'}-{target}{batch}" + (f'-fixed{pitch}' if pitch else '')
    try:
        records = list(map(box_bytes if box else case_bytes, cases))
        output = execute(target, built, records, data, name, box, bool(pitch))
        bad = (check_boxes if box else check)(target, font, cases, output)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        bad = [(index, f'did not run: {type(error).__name__}') for index in range(len(cases))]
    lines = [f"FAIL {target} {'box ' if box else ''}batch {batch} case {index} "
             f"(height {font['h']}): {what}" for index, what in bad[:3]]
    return len(cases), len(bad), lines


def test(target, seed, box=False, fixed=False):
    """Run a target's batches and report; return True if all match"""
    what = ('boxes' if box else 'wrapped texts') + (' after pf_set_fixed' if fixed else '')
    try:
        built = (build_zx(box, fixed) if target == 'zx' else
                 build_coco(box, fixed) if target == 'coco' else None)
    except (subprocess.CalledProcessError, OSError) as error:
        print(f'{target}: FAIL, build of the {what}: {type(error).__name__}', flush=True)
        return False
    batches = COCO_BATCHES if target == 'coco' else BOX_BATCHES if box else BATCHES
    jobs = [(target, batch, seed, built, box, fixed and run.PITCHES[batch])
            for batch in range(batches)]
    if target == 'coco':        # one XRoar at a time
        results = list(map(random_batch, jobs))
    else:
        with Pool(4) as pool:
            results = pool.map(random_batch, jobs)
    for result in results:
        for line in result[2]:
            print(line)
    total, wrong = (sum(result[i] for result in results) for i in range(2))
    print(f'{target}: {total - wrong} of {total} {what} match the model', flush=True)
    return not wrong


def timing():
    """Cycles a character on the Atari, with the font of run.py's timing()"""
    rnd.seed(5)
    font = run.font(9, 32, 96)
    usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]
    font['w'] = [usual[i % 16] for i in range(96)]
    font['rows'] = [[rnd.getrandbits(width) for width in font['w']] for _ in range(9)]
    data = bytes(run.font_bytes(font))
    words = b'it was the best of times, it was the worst of times, it was the age of wisdom, '
    text = (words * 6)[:400]

    def cycles(count, style, fixed=False):
        records = [case_bytes((100, 300, style, text))] * count
        program = build_6502('atari', records, data, 'wrap-time', False, 'NOOUT=1',
                             fixed=fixed)
        output = subprocess.run(['sim65', '-c', '-x', '1000000000', program],
                                capture_output=True, timeout=300).stdout
        return int(re.search(rb'(\d+) cycles', output)[1])

    for name, style in ('pf_wrap', PLAIN), ('pf_wrap_styled', run.BOLD | run.ITALIC):
        each = (cycles(21, style) - cycles(1, style)) / 20 / len(text)
        look = '' if style & PLAIN else ', bold italic'
        print(f'{name:14} {each:5.0f} cycles a character, {CLOCK / each:6.0f} a second '
              f"({len(text)} characters, width 300{look}; no output, the driver's loop included)")
    font['w'] = [6] * 96
    font['rows'] = [[rnd.getrandbits(6) for _ in range(96)] for _ in range(9)]
    data = bytes(run.font_bytes(font))
    for fixed in (False, True):
        each = (cycles(21, PLAIN, fixed) - cycles(1, PLAIN, fixed)) / 20 / len(text)
        print(f"pf_wrap{' after pf_set_fixed' if fixed else ''}: {each:.0f} cycles a character, "
              'all glyphs 6 wide')


def main():
    arguments = list(ARGUMENTS)
    seed = int(arguments.pop(0)) if arguments and arguments[0].isdigit() else 1
    unknown = [target for target in arguments if target not in TARGETS]
    if unknown:
        sys.exit(f"unknown target {unknown[0]}; there are {', '.join(TARGETS)}")
    targets = ['atari'] if '--mads' in OPTIONS else arguments or list(TARGETS[:-1])
    good = True
    for target in targets:
        good = test(target, seed) and good
    for target in targets:
        if target in BOX_TARGETS:
            good = test(target, seed, box=True) and good
    for target in targets:
        good = test(target, seed, fixed=True) and good
        if target in BOX_TARGETS:
            good = test(target, seed, box=True, fixed=True) and good
    if 'atari' in targets:
        try:
            timing()
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, TypeError) as error:
            print(f'timing: FAIL, {type(error).__name__}')
            good = False
    sys.exit(not good)


if __name__ == '__main__':
    main()
