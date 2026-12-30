#!/usr/bin/env python3
"""Test the libraries that tools/sdcclib.py converts for SDCC, built from src/z88dk here:
that linked with sdldz80 they are byte for byte what z88dk-z80asm makes of the sources; and
that through the C API, called by sdcc_driver.c, they draw, wrap and make fonts as the models
say, on the Spectrum in z88dk-ticks and on the MSX in openMSX. The MSX library with all screens
draws run_msx2.py's batches there, and boxes in SCREEN 5, 6, 7 and 8.
Usage: run_sdcc.py [--tables=K] [seed]   (--tables: PF_TABLES, 4, 2 or 0)"""
import glob
import os
import random
import re
import subprocess
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # TABLES, SEED, out
import run_msx                  # make_batch(), emulate(), check()
import run_msx2 as msx2         # make_batch(), model(), check()
import run_zx                   # check()
ARGV = sys.argv[:]
import run_wrap                 # make_batch(), check(), check_boxes(); it edits sys.argv
sys.argv[:] = ARGV

OUT = os.path.join(run.out, 'sdcc')
SOURCES = sorted(glob.glob(ROOT + '/src/z88dk/p*.asm'))
TARGETS = dict(msx=['__MSX__'], zx=['__SPECTRUM__'], msxall=['__MSX__', 'PF_ALL'])
ORG, CASES, RAM = 0x5B00, 0xA800, 0x8000            # the program in z88dk-ticks
ROM, MSX_CASES, MSX_RAM, MSX_STACK = 0x4000, 0x6000, 0xC000, 0xF380
# The library with all screens: more RAM, and openMSX puts cases.bin in it, at msx2.BASE, as
# the code takes more of the cartridge
ALL_RAM = 0x8000
RAM_AREAS = '_INITIALIZED', '_DATA', '_BSEG', '_BSS', '_HEAP'
PLAIN_BATCHES, STYLED_BATCHES, MSX_PLAIN, MSX_STYLED = 6, 4, 4, 2
WRAP_BATCHES, BOX_BATCHES = 3, 2
# run_msx2's batches: of SCREEN 5 to 8 all pages, two that change pages, ones that start in the
# default colors; plain and styled ones
BATCHES_ALL = {2: ((0, 1, 2), (0, 1)), 4: ((0,), ()), 'switch': ((0, 1, 2, 3), (0, 1)),
               **{n: ((1, 8, 10, 12, 14, 15), (0, 3, 4, 6, 7)) for n in msx2.SCREENS}}
BITMAP_BOXES = 3
BOXES, BOX_SIZE, NEWLINE = 20, 128, 10      # pf_draw_box's lines have up to 127 characters
run_msx.BIOS_END = ROM          # count the driver's own VRAM accesses too


# Building

def command(*words, cwd):
    done = subprocess.run(words, cwd=cwd, capture_output=True, text=True)
    if done.returncode or 'ASlink-Warning' in done.stdout + done.stderr:
        sys.exit(f"FAIL: {' '.join(words)}\n{done.stdout}{done.stderr}")


def defines(target):
    return ['-D' + name for name in TARGETS[target]]


def sources(target):
    return SOURCES + (sorted(glob.glob(ROOT + '/src/msx/pf_screen*.asm'))
                      if target == 'msxall' else [])


def library(target):
    """The z88dk library as the Makefile makes it, converted; return the new one's path"""
    work = os.path.join(OUT, target)
    os.makedirs(work + '/objects', exist_ok=True)
    for old in 'z88dk.lib', 'propfont.lib':
        if os.path.exists(f'{work}/{old}'):
            os.remove(f'{work}/{old}')
    command('z88dk-z80asm', f'-x={work}/z88dk.lib', f'-O={work}/objects', *defines(target),
            '-DPF_TABLES=' + run.TABLES, f'-I{ROOT}/src/z88dk', *sources(target), cwd=work)
    command(sys.executable, ROOT + '/tools/sdcclib.py', work + '/z88dk.lib',
            work + '/propfont.lib', work + '/converted', cwd=work)
    return work + '/propfont.lib'


def link(work, bases, inputs):
    """Link with sdldz80; return {address: byte}, the symbols and {area: (address, size)}"""
    command('sdldz80', '-nmiw', *(word for name, value in bases.items()
                                 for word in ('-g' if name.startswith('__') else '-b',
                                              f'{name}=0x{value:04X}')),
            'linked.ihx', *inputs, cwd=work)
    image = {}
    with open(work + '/linked.ihx') as source:
        for line in source:
            record = bytes.fromhex(line[1:].strip())
            if record[3] == 0:
                at = record[1] << 8 | record[2]
                for offset, value in enumerate(record[4:-1]):
                    assert at + offset not in image, f'{work}: two bytes at ${at + offset:04X}'
                    image[at + offset] = value
    with open(work + '/linked.map') as source:
        text = source.read()
    symbols = {name: int(value, 16) for value, name in
               re.findall(r'^ +([0-9A-F]{8}) +(\S+)', text, re.M)}
    areas = {name: (int(at, 16), int(size, 16)) for name, at, size in
             re.findall(r'^(_\w+) +([0-9A-F]{8}) +([0-9A-F]{8}) =', text, re.M)}
    return image, symbols, areas


def flat(image, start, end):
    return bytes(image.get(at, 0) for at in range(start, end))


def identical(target, lib):
    """Is the code of all the modules the same from both linkers, not on a page boundary?"""
    work = os.path.join(OUT, target, 'identical')
    os.makedirs(work, exist_ok=True)
    base = 0x8123
    command('z88dk-z80asm', '-b', f'-r=0x{base:04X}', *defines(target),
            '-DPF_TABLES=' + run.TABLES, f'-I{ROOT}/src/z88dk', '-O.', '-o=app.bin',
            *sources(target), cwd=work)
    stems = [os.path.splitext(os.path.basename(source))[0] for source in sources(target)]
    members = subprocess.run(['sdar', 't', lib], capture_output=True, text=True,
                             check=True).stdout.split()
    if sorted(members) != sorted(stem + '.rel' for stem in stems):
        print(f'FAIL {target}: the library has {members}')
        return False
    command('sdar', 'x', lib, cwd=work)
    with open(work + '/areas.s', 'w') as target_file:
        target_file.write(''.join(f'\t.area {name}\n' for name in
                                  ('_CODE', '_INITIALIZER', '_INITIALIZED', '_DATA')))
    command('sdasz80', '-o', 'areas.rel', 'areas.s', cwd=work)
    image, _, areas = link(work, dict(_CODE=0x100, _INITIALIZER=0x1000, _INITIALIZED=base),
                           ['areas.rel'] + [stem + '.rel' for stem in stems])
    start, size = areas['_INITIALIZER']
    data, buffers = areas['_DATA']
    with open(work + '/app.bin', 'rb') as source:
        want = source.read()
    got = flat(image, start, start + size)
    problems = []
    if areas['_INITIALIZED'] != (base, size) or data != base + size:
        problems.append(f'areas are not one after the other: {areas}')
    if len(want) not in (size, size + buffers):
        problems.append(f'z80asm made {len(want)} bytes; sdld has {size} of code, {buffers} of buffers')
    if got != want[:size]:
        wrong = [at for at in range(min(size, len(want))) if got[at] != want[at]]
        first = wrong[0] if wrong else len(want)
        problems.append(f'{len(wrong)} code bytes differ, the first at ${base + first:04X}')
    for problem in problems:
        print(f'FAIL {target}: {problem}')
    if not problems:
        print(f'{target}: {size} bytes of code from {len(stems)} modules are the same from '
              'sdldz80 and z80asm')
    return not problems


def program(target, mode, lib, screen=0):
    """Compile and link sdcc_driver.c; return the program and the addresses of its symbols.
    It starts at ORG, for z88dk-ticks, unless mode is MSX or the target is msxall: then it is
    a cartridge's. screen is where msxall's BOX draws."""
    every = target == 'msxall'
    cartridge = mode == 'MSX' or every
    work = os.path.join(OUT, target, mode.lower() + str(screen or ''))
    os.makedirs(work, exist_ok=True)
    cases = msx2.BASE if every else MSX_CASES if cartridge else CASES
    command('sdasz80', '-plosgff', '-o', 'crt0.rel', HERE + '/sdcc_crt0.s', cwd=work)
    command('sdcc', '-mz80', *defines(target), f'-D{mode}', f'-DCASES=0x{cases:04X}',
            f'-DSCREEN={screen}', f'-I{ROOT}/src/z88dk', '-c', HERE + '/sdcc_driver.c', '-o',
            'driver.rel', cwd=work)
    msx_ram = ALL_RAM if every else MSX_RAM
    start, ram, stack = (ROM + 16, msx_ram, MSX_STACK) if cartridge else (ORG, RAM, 0xFFF0)
    sdcc = subprocess.run(['sdcc', '-mz80', '--print-search-dirs'], capture_output=True,
                          text=True, check=True).stdout
    libraries = re.search(r'^libdir:\n(.*)$', sdcc, re.M)[1]
    image, symbols, areas = link(work, dict(_CODE=start, _INITIALIZED=ram, __stack_top=stack),
                                 ['crt0.rel', 'driver.rel', lib, '-k', libraries, '-l', 'z80'])
    limit, top = (MSX_STACK - 0x200, MSX_CASES) if cartridge else (CASES, RAM)
    if every:
        limit, top = msx2.BASE, ALL_RAM
    for name in RAM_AREAS:
        at, size = areas.get(name, (0, 0))
        assert not size or ram <= at and at + size <= limit, f'{work}: {name} ends at ${at + size:04X}'
    assert start <= min(image) and max(image) < top, f'{work}: the program ends at ${max(image):04X}'
    return flat(image, start, max(image) + 1), symbols


# Running

def ticks(built, data, name):
    """As run_zx.ticks(), with the program at ORG and cases.bin at CASES"""
    code, symbols = built
    work = os.path.join(OUT, 'runs', name)
    os.makedirs(work, exist_ok=True)
    assert len(data) <= run_zx.MOST, 'cases.bin is too long'
    with open(work + '/image.bin', 'wb') as target:
        target.write(code.ljust(CASES - ORG, b'\0') + data)
    output = subprocess.run(['z88dk-ticks', '-l', f'0x{ORG:04X}', '-pc', f'{ORG:04X}',
                             '-end', f"{symbols['_all_done']:04X}", '-iochar', '85',
                             '-w', '10', 'image.bin'],
                            cwd=work, capture_output=True, timeout=120).stdout
    return re.sub(rb'\d+\n\Z', b'', output)                 # less the cycle count


def cartridge(built, data, name, results='measured', length=2):
    """Run the cartridge in openMSX, as run_msx.emulate()"""
    code, symbols = built
    work = os.path.join(OUT, 'runs', name)
    os.makedirs(work, exist_ok=True)
    for old in 'vram.bin', 'fast.txt':
        if os.path.exists(f'{work}/{old}'):
            os.remove(f'{work}/{old}')
    every = name.startswith(('screen', 'switch'))
    header = b'AB' + (ROM + 16).to_bytes(2, 'little') + bytes(12)
    image = header + code
    if not every:
        image = image.ljust(MSX_CASES - ROM, b'\xff') + data
    assert len(image) <= 0x4000, 'the cartridge is over 16K'
    with open(work + '/test.rom', 'wb') as target:
        target.write(image.ljust(0x4000, b'\xff'))
    labels = {label: symbols['_' + label] for label in ('case_done', 'all_done')}
    labels['measured'] = symbols['_' + results]
    if not every:
        return run_msx.emulate(work, labels)
    with open(work + '/cases.bin', 'wb') as target:
        target.write(data)
    with open(work + '/fill.bin', 'wb') as target:
        target.write(msx2.initial())
    in_cartridge = '[pc_in_slot 1]'     # the BIOS has code at the driver's addresses
    labels.update(results=labels['measured'], length=length, fill_here=symbols['_fill_here'],
                  loaded=symbols['_loaded'], base=msx2.BASE, vram=msx2.VRAM,
                  r14='[debug read {VDP regs} 14]', first=in_cartridge, when=in_cartridge)
    with msx2.setup(None):
        return run_msx.emulate(work, labels)


# Boxes on the MSX2's screens: run_wrap's lines, drawn as run_msx2's model draws them

run_wrap.WIDTH['wide'], run_wrap.NEWLINE['wide'] = 512, NEWLINE


def random_boxes(screen, font, rnd):
    """[(page, colour bytes, box)], box as run_wrap's: (mode, x, y, width, height, spacing,
    style, text). Most are across a line where register 14 changes, or reach the bottom; many
    are over the right edge, and on the 512 pixel screens in the right half."""
    wide, bank = msx2.SCREENS[screen].width, msx2.SCREENS[screen].bank
    cases = []
    for index in range(BOXES):
        mode, x, _, width, height, spacing, style, text = run_wrap.random_box(
            'wide' if wide == 512 else 'zx', font, 300)
        if index % 4 < 2:       # across a bank's line
            y = rnd.choice(range(bank, 212, bank)) - rnd.randrange(1, 48)
            height = rnd.randrange(60, 120)
        elif index % 4 == 2:    # to the bottom of the screen, or past it
            y = rnd.randrange(150, 200)
            height = rnd.randrange(max(0, 200 - y), 256)
        else:
            y = rnd.randrange(-30, 212)
        if index % 5 == 1:      # over the right edge
            x, width = wide - rnd.randrange(20, 120), 200
        elif index % 5 == 2:    # up to it, exactly
            width = rnd.randrange(60, wide // 2 + 1)
            x = wide - width
        elif index % 5 == 3 and wide == 512:    # the whole width, or across x = 256
            x = rnd.choice([0, rnd.randrange(150, 250)])
            width = 512 - x
        pair = rnd.randrange(256), rnd.randrange(256)
        cases.append((rnd.randrange(msx2.SCREENS[screen].pages), pair,
                      (mode, x, y, width, height, spacing, style, text)))
    return cases


def draw_box(screen, font, page, pair, box, vram):
    """Draw a box into vram; return (offset of the rest or DONE, lines drawn)"""
    mode, x, y, width, height, spacing, style, text = box
    style = 0 if style & run_wrap.PLAIN else style & 63
    start, left, drawn = 0, height, 0
    for rest, line in run_wrap.model(font, text, BOX_SIZE, width, style, NEWLINE)[:-1]:
        if left < font['h']:
            return start, drawn
        msx2.model(screen, (mode | style << 3, 0, msx2.SCREENS[screen].width, 0, msx2.H, x, y,
                            line, pair, page), font, vram)
        step = spacing or font['h']
        y, left, drawn, start = y + step, max(0, left - step), drawn + 1, rest
    return run_wrap.DONE, drawn


def make_boxes(screen, batch):
    """A font, cases.bin and the boxes"""
    rnd = run_wrap.rnd
    rnd.seed(run.SEED * 1000 + 700 + batch + 100000 * screen)
    height = run.styled_heights(batch, 1)[0]
    font = run.font(height, rnd.choice([1, 32]), rnd.choice([40, 96, 191]), bool(batch & 1))
    data = run_wrap.columns(bytes(run.font_bytes(font)))
    cases = random_boxes(screen, font, rnd)
    records = [bytes([page, *pair]) + run_wrap.box_bytes(box) for page, pair, box in cases]
    while 3 + len(data) + sum(map(len, records)) > msx2.MOST:
        records.pop()
        cases.pop()
    return font, run_wrap.binary(records, data, msx2.BASE), cases


def check_boxes(screen, font, cases, dumps):
    """Return [(case number, what is wrong)]. Carries on from the actual VRAM."""
    size = msx2.VRAM + 4
    vram, bad = msx2.initial(), []
    for index, (page, pair, box) in enumerate(cases):
        got = dumps[index * size:(index + 1) * size]
        if len(got) != size:
            bad.append((index, 'no dump'))
            continue
        rest, drawn = draw_box(screen, font, page, pair, box, vram)
        what = []
        if got[:msx2.VRAM] != vram:
            what.append(msx2.pixels(screen, got[:msx2.VRAM], vram))
            vram = bytearray(got[:msx2.VRAM])
        if got[msx2.VRAM]:
            what.append(f'register 14 is {got[msx2.VRAM]}')
        ours = int.from_bytes(got[msx2.VRAM + 1:msx2.VRAM + 3], 'little'), got[msx2.VRAM + 3]
        if ours != (rest, drawn):
            what.append(f'rest {ours[0]} and {ours[1]} lines, want {rest} and {drawn}')
        if what:
            mode, x, y, width, height, spacing, style, text = box
            fg, bg = msx2.colors(screen, pair)
            bad.append((index, f'mode {mode} x {x} y {y} width {width} height {height} spacing '
                        f'{spacing} style byte {style} color {fg} on {bg} page {page}, '
                        f'{len(text)} characters: {"; ".join(what)}'))
    return bad


def job(arguments):
    """One batch: return (group, cases, wrong, too-fast accesses, finished, messages)"""
    group, batch, built = arguments
    machine, kind = group
    fast, done, lines = 0, True, []
    every = machine.startswith('screen') or machine == 'switch'
    screen = int(machine[6:]) if machine.startswith('screen') else 0
    if every:
        if kind == 'box':
            font, data, cases = make_boxes(screen, batch)
        else:
            drawings = msx2.make_batch(screen or machine, batch, kind == 'styled')
            font, data, cases = drawings.fonts[0], drawings.data, drawings.cases
    elif kind in ('wrap', 'box'):
        box = kind == 'box'
        font, data, cases = run_wrap.make_batch('zx', batch, run.SEED, box)
        records = list(map(run_wrap.box_bytes if box else run_wrap.case_bytes, cases))
    else:
        base, most = ((MSX_CASES, run_msx.MOST) if machine == 'msx' else (CASES, run_zx.MOST))
        font, _, cases, data = run_msx.make_batch(batch, base, most, kind == 'styled')
    name = f'{machine}-{kind}{batch}'
    try:
        if every:
            box = kind == 'box'
            dumps, fast, where, done = cartridge(built, data, name,
                                                 *(('results', 3) if box else ()))
            bad = (check_boxes(screen, font, cases, dumps) if box else
                   msx2.check(drawings, dumps, registers=False))
        elif kind in ('wrap', 'box'):
            output = ticks(built, run_wrap.binary(records, data, CASES), name)
            bad = (run_wrap.check_boxes if box else run_wrap.check)('zx', font, cases, output)
        elif machine == 'zx':
            bad = run_zx.check(cases, font, ticks(built, data, name))
        else:
            dumps, fast, where, done = cartridge(built, data, name)
            bad = run_msx.check(cases, font, dumps)
        if machine != 'zx':
            if fast:
                lines.append(f'{name}: {fast} too-fast accesses, first at {" ".join(where)}')
            if not done:
                lines.append(f'{name}: all_done not reached')
    except subprocess.TimeoutExpired:
        bad = [(index, 'did not finish') for index in range(len(cases))]
    lines += [f"FAIL {name} case {index} (height {font['h']}): {what}" for index, what in bad[:3]]
    return group, len(cases), len(bad), fast, done, lines


def charsets(built):
    """pf_from_charset on both machines and pf_from_full_charset on the MSX, on a random set"""
    rnd = random.Random(run.SEED)
    chars = [[rnd.getrandbits(8) & rnd.choice([0, 0x18, 0x3C, 0x7E, 0xFF, 0xF0, 0x01])
              for _ in range(8)] for _ in range(256)]
    for code in 1, 32, 127, 255:
        chars[code] = [0] * 8

    def font(first, count):     # what run_msx.charset_test() expects, and the byte after it
        widths, glyphs = [], []
        for char in chars[first:first + count]:
            used = [i for i in range(8) if any(row & 0x80 >> i for row in char)]
            left = used[0] if used else 0
            widths.append(min(used[-1] - left + 2, 8) if used else 4)
            glyphs += [row << left & 255 for row in char]
        return bytes([8, first, count, 7] + widths + glyphs + [0x55])

    good = True
    for target, want in ('zx', font(32, 96)), ('msx', font(32, 96) + font(1, 255)):
        same = ticks(built[target], bytes(sum(chars, [])), 'charset-' + target) == want
        print(f"{target}: fonts from character sets {'match' if same else 'FAIL: differ from'} "
              'the model')
        good = good and same
    return good


def main():
    libraries = {target: library(target) for target in TARGETS}
    good = True
    for target, lib in libraries.items():
        good = identical(target, lib) and good
    emulator = os.path.exists(run_msx.OPENMSX)
    zx = program('zx', 'DRAW', libraries['zx'])
    groups = [(('zx', 'random'), PLAIN_BATCHES, zx), (('zx', 'styled'), STYLED_BATCHES, zx),
              (('zx', 'wrap'), WRAP_BATCHES, program('zx', 'WRAP', libraries['zx'])),
              (('zx', 'box'), BOX_BATCHES, program('zx', 'BOX', libraries['zx']))]
    if emulator:
        msx = program('msx', 'MSX', libraries['msx'])
        groups += [(('msx', 'random'), MSX_PLAIN, msx), (('msx', 'styled'), MSX_STYLED, msx)]
        drawing = program('msxall', 'MSX', libraries['msxall'])
        for screen, (plain, styled) in BATCHES_ALL.items():
            target = screen if screen == 'switch' else f'screen{screen}'
            groups += [((target, 'random'), plain, drawing), ((target, 'styled'), styled, drawing)]
            if screen in msx2.SCREENS:
                groups.append(((target, 'box'), BITMAP_BOXES,
                               program('msxall', 'BOX', libraries['msxall'], screen)))
    jobs = [(group, batch, built) for group, batches, built in groups
            for batch in (range(batches) if isinstance(batches, int) else batches)]
    jobs.sort(key=lambda item: item[0][0] == 'zx')          # the slowest first
    with Pool(4) as pool:
        results = pool.map(job, jobs, chunksize=1)
    what = dict(random='random drawings', styled='styled drawings', wrap='wrapped texts',
                box='boxes')
    for group, _, _ in groups:
        ours = [result for result in results if result[0] == group]
        for result in ours:
            for line in result[5]:
                print(line)
        if not ours:
            continue
        total, wrong, fast = (sum(result[i] for result in ours) for i in (1, 2, 3))
        print(f'{group[0]}: {total - wrong} of {total} {what[group[1]]} match the model')
        if group[0] != 'zx':
            print(f'{group[0]}: {fast} too-fast VRAM accesses')
        good = good and not wrong and not fast and all(result[4] for result in ours)
    if not emulator:
        print(f'msx: drawings SKIPPED, no openMSX at {run_msx.OPENMSX}')
    charset_programs = {target: program(target, 'CHARSET', libraries[target])
                        for target in ('zx', 'msx')}
    good = charsets(charset_programs) and good
    sys.exit(not good)


if __name__ == '__main__':
    main()
