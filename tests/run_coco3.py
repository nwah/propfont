#!/usr/bin/env python3
"""Draw random strings with the CoCo 3 library (80 and 160 bytes a line) on XRoar's CoCo 3
and compare the screen, and the room around it, with a plain model; then time typical text.
Then the same for the styled text of pf_style.
Usage: run_coco3.py [--bytes=80|160] [--styled] [--tables=0] [seed]
(--styled: only the styled part; --tables=0: without the shift tables)"""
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
WIDTHS = [int(a[8:]) for a in sys.argv if a.startswith('--bytes=')] or [80, 160]
sys.argv = [a for a in sys.argv if not a.startswith('--bytes=')]     # run.py reads the rest
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # font(), font_bytes(), styled(); run.rnd is our generator
import run_coco                 # segments(), with_cases() is not used: CASES differs
import run_msx                  # model(), width(), serialise()
from pfcol import columns

rnd = run.rnd
TABLES = [] if run.TABLES == '4' else ['-DPF_TABLES=' + run.TABLES]
BUILD = os.path.relpath(run.out, ROOT) + '/coco3'
XROAR = run_coco.XROAR
CASES, MOST = 0x3800, 0x2800                # cases.bin and its largest size
# What tests/coco3_driver.asm maps: the screen, and room around it
REGION, REGEND, SCREEN = 0x6000, 0xF800, 0x6400
MARGIN = SCREEN - REGION
HEIGHT = 225                                # the tallest screen
LINES = (0, 1, 2, 7, 8, 100, 191, 192, 200, 224)     # the pf_line calls of the driver
BATCHES, STYLED_BATCHES, COUNT = 10, 6, 16
CLOCKS = 1789772, 894886                    # Hz: double and normal speed
FIELD = 262 * 114                           # CPU cycles in a video field at double speed
FIELDS = 256                                # how long the driver times for
LINK_SCRIPT = '''section start load 1000
section code
section rodata
section rwdata
section bss,bss
entry start
'''
PATTERN = bytes((a & 255) ^ ((a >> 8) * 37 + 11) & 255 for a in range(REGION, REGEND))


def assemble(stride, styling=False, tool=None):
    """Build the driver and the library; return the program.
    Paths are relative to ROOT, the only directory the defoogi container sees."""
    tool = ([] if shutil.which('lwasm') else ['defoogi']) if tool is None else tool
    directory = f'{BUILD}-{stride}' + ('-styled' if styling else '')
    sources = ['tests/coco3_driver.asm', 'src/cmoc/propfont.asm']
    sources += ['src/cmoc/pf_style.asm'] if styling else []
    defines = [f'-DPF_COCO3={stride}'] + (['-DSTYLED=1'] if styling else [])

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
        assert int(start, 16) + int(length, 16) <= CASES, f'section {name} runs into cases.bin'
    with open(f'{ROOT}/{directory}/driver.bin', 'rb') as source:
        return source.read()


def with_cases(program, data):
    """The program with cases.bin added as one more segment at CASES"""
    assert len(data) <= MOST, 'cases.bin is too long'
    trailer = run_coco.segments(program)[1]
    header = b'\0' + len(data).to_bytes(2, 'big') + CASES.to_bytes(2, 'big')
    return program[:-len(trailer)] + header + data + trailer


def emulate(program, data, name):
    """Run the program with cases.bin in XRoar; return what comes out of the Becker port
    from the driver's first bytes on, or b'' without them."""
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
        deadline = time.monotonic() + 120
        try:
            connection = server.accept()[0]
            with connection:
                while True:
                    connection.settimeout(max(deadline - time.monotonic(), 0.01))
                    piece = connection.recv(65536)
                    if not piece:
                        break
                    received += piece
                    if received.endswith(b'DONE'):      # the driver is in its last loop
                        break
        except socket.timeout:
            print(f'{name}: XRoar timed out (see {work}/xroar.log)')
        finally:
            if emulator.poll() is None:
                emulator.kill()             # it ignores SIGTERM
                emulator.wait()
    at = received.find(b'PF3!')
    return bytes(received[at:]) if at >= 0 else b''


def emulate_timing(program, data, name, size):
    """As emulate, for a run that ends without DONE: stop after size bytes"""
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
             '-no-ratelimit', '-run', 'test.bin', '-timeout', '120'],
            cwd=work, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        deadline = time.monotonic() + 60
        try:
            connection = server.accept()[0]
            with connection:
                while True:
                    at = received.find(b'PF3!')
                    if at >= 0 and len(received) >= at + size:
                        break
                    connection.settimeout(max(deadline - time.monotonic(), 0.01))
                    piece = connection.recv(65536)
                    if not piece:
                        break
                    received += piece
        except socket.timeout:
            print(f'{name}: XRoar timed out (see {work}/xroar.log)')
        finally:
            if emulator.poll() is None:
                emulator.kill()
                emulator.wait()
    at = received.find(b'PF3!')
    return bytes(received[at:at + size]) if at >= 0 else b''


def make_cases(f, stride):
    """Cases for a screen of stride bytes a line: the first ones are fixed kinds"""
    w = stride * 8

    def chars(count, pool=None):
        if pool:
            return bytes(rnd.choice(pool) for _ in range(count))
        return bytes(rnd.randrange(1, 256) if rnd.random() < .05 else
                     f['first'] + rnd.randrange(f['count']) & 255 or 1 for _ in range(count))

    present = sorted(range(f['count']), key=f['w'].__getitem__)
    widest = [f['first'] + g & 255 or 1 for g in present[-12:]]
    edges = [x for x in (256, 512, 1024, w) if x <= w]
    cases = []
    for i in range(COUNT):
        b = rnd.choice([HEIGHT, 192, 200])
        l, r, t = 0, w, 0
        y = rnd.randrange(-f['h'] + 1, b)
        kind = i % 8
        if kind == 0:           # across the whole screen, from the left or before it
            x = rnd.choice([0, 1, 7, -rnd.randrange(1, 40), -rnd.randrange(400, 3000)])
            text = chars(300 if x > -100 else 700)
        elif kind == 1:         # clip edges at and next to 256, 512, 1024 and the right edge
            l, r = sorted(rnd.sample([max(0, e + d) for e in [0] + edges
                                      for d in (-9, -8, -1, 0, 1, 8) if e + d <= w], 2))
            x = rnd.choice([l, l - rnd.randrange(0, 40), rnd.randrange(-20, max(1, l + 1))])
            text = chars(300)
        elif kind == 2:         # short text of the widest glyphs over an edge or column 128
            at = rnd.choice(edges + [0, 127 * 8, 128 * 8 if w > 1024 else 64 * 8])
            x = at - rnd.randrange(0, 60)
            text = chars(rnd.randrange(1, 4), widest)
            y = rnd.randrange(0, HEIGHT - f['h'])
        elif kind == 3:         # a narrow window anywhere
            l = rnd.randrange(0, w)
            r = min(w, l + rnd.randrange(0, 20))
            x = l - rnd.randrange(0, 60)
            text = chars(rnd.choice([2, 5, 20]))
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
            text = chars(rnd.choice([0, 1, 2, 5, 20, 70, 300]))
        mode = i % 5 if kind == 0 else rnd.randrange(5)
        cases.append((mode, l, r, t, b, x, y, text))
    return cases


def make_batch(job):
    """Font, cases and cases.bin of a batch"""
    stride, n, styling = job
    order = run.random.Random(run.SEED + stride).sample(range(1, 17), 16)
    height = order[(n + (BATCHES if styling else 0)) % 16]
    rnd.seed(run.SEED * 100000 + stride * 100 + n + 50 * styling)
    wide = bool(n & 1)
    f = run.font(height, rnd.choice([1, 32, 65]), rnd.choice([40, 96, 191]), wide)
    data, cases = columns(bytes(run.font_bytes(f))), make_cases(f, stride)
    while len(run_msx.serialise(cases, data, CASES)) > MOST:    # shorten the longest text
        i = max(range(len(cases)), key=lambda i: len(cases[i][7]))
        cases[i] = cases[i][:7] + (cases[i][7][:len(cases[i][7]) * 7 // 8],)
    if styling:
        cases = run.restyle(cases)      # the same size
    return f, wide, cases, run_msx.serialise(cases, data, CASES)


def check(stride, cases, f, output):
    """Return ([(case number, what differs)], [other failures])"""
    def address(px, py):
        return MARGIN + py * stride + (px >> 3)

    def fail(what):
        return [(index, what) for index in range(len(cases))], [what]

    other, at = [], 4 + 2 * len(LINES)
    if len(output) < at:
        return fail(f'nothing from the driver ({len(output)} bytes)')
    for index, line in enumerate(LINES):
        got = int.from_bytes(output[4 + 2 * index:6 + 2 * index], 'big')
        if got != SCREEN + line * stride:
            other.append(f'pf_line({line}) is ${got:04X}, want ${SCREEN + line * stride:04X}')
    bad = []
    for index, case in enumerate(cases):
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
        want = bytearray(PATTERN)
        run_msx.model(case, f, want, address)
        wrong = [] if got == want else [i for i in range(len(want)) if got[i] != want[i]]
        expected = run_msx.width(case, f)
        if wrong:
            first = wrong[0]
            bit = 8 - (got[first] ^ want[first]).bit_length()
            offset = first - MARGIN
            y, column = divmod(offset, stride)
            where = f'pixel x={column * 8 + bit} y={y}' if 0 <= y < HEIGHT else \
                    f'outside the screen at offset {offset},'
            bad.append((index, f'{where} is {got[first] >> 7 - bit & 1}, {len(wrong)} bytes differ'))
        elif width != expected:
            bad.append((index, f'width {width}, want {expected}'))
    if output[at:] != b'DONE':
        other.append('no DONE after the last case')
    return bad, other


def batch(job):
    """Run one batch in XRoar. One XRoar at a time: called in a loop, and only the models
    of check() run side by side."""
    program, key = job
    stride, n, styling = key
    f, wide, cases, data = make_batch(key)
    return key, f, wide, cases, emulate(program, data, f'coco3-{stride}-{"s" if styling else ""}{n}')


def verify(result):
    (stride, n, styling), f, wide, cases, output = result
    bad, other = check(stride, cases, f, output)
    label = f'{stride} bytes, batch {"s" if styling else ""}{n}'
    lines = [f'FAIL {label}: {what}' for what in other[:3]]
    for index, what in bad[:3]:
        case = cases[index]
        style = f' style {case[0] >> 3},' if styling else ''
        lines.append(f"FAIL {label} case {index}: mode,l,r,t,b,x,y={(case[0] & 7,) + case[1:7]} "
                     f"{len(case[7])} chars,{style} height {f['h']} wide {wide}: {what}")
    return len(cases), len(bad) + bool(other and not bad), lines


def timing(program, stride, styling=False):
    """The same texts, fonts and position as in run_coco.py"""
    text = b'It was the best of times, it was the worst of times, it was'
    usual = [4, 6, 5, 6, 5, 5, 6, 5, 6, 5, 7, 5, 6, 3, 5, 6]

    def font(height, widths):
        rnd.seed(5)
        face = run.font(height, 32, 96)
        face['w'] = widths
        face['rows'] = [[rnd.getrandbits(width) for width in widths] for _ in range(height)]
        return face

    def cycles(mode, string, face):
        """Cycles a draw, with the driver's loop around it"""
        case = (mode, 0, stride * 8, 0, 192, 3, 8, string)
        data = bytearray(run_msx.serialise([case], columns(bytes(run.font_bytes(face))), CASES))
        data[2] = 0                     # a count of 0: a timing run
        output = emulate_timing(program, bytes(data), f'coco3-{stride}-time' +
                                ('-s' if styling else ''), 6 + 2 * len(LINES))
        assert output, 'timing: nothing from the driver'
        draws = int.from_bytes(output[-2:], 'big')
        assert draws, 'timing: nothing was drawn'
        return FIELDS * FIELD / draws

    def report(name, mode, string, face, what):
        width = run_msx.width((mode, 0, 0, 0, 0, 0, 0, string), face)
        assert 3 + width <= stride * 8, f'{what}: the text is {width} pixels wide'
        each = (cycles(mode, string, face) - cycles(mode, b'', face)) / len(string)
        fast, slow = (f'{clock / each:5.0f}' for clock in CLOCKS)
        print(f'{stride:3} bytes {name:7} {each:5.0f} cycles a character, {fast} a second at 1.79 MHz, '
              f'{slow} at 0.89 ({what})', flush=True)

    narrow = font(9, [usual[i % 16] for i in range(96)])
    if styling:
        report('b+i', 1 | 3 << 3, text[:36], narrow, '9 rows, 36 characters')
        return
    for name, mode in ('OR', 0), ('COPY', 1), ('INVERT', 2), ('XOR', 3), ('ERASE', 4):
        report(name, mode, text[:46], narrow, '9 rows, 46 characters')
    for height in 8, 11, 16:
        report('COPY', 1, text[:46], font(height, narrow['w']), f'{height} rows, 46 characters')
    report('COPY', 1, text[:20], font(9, [12] * 96), '12 pixels wide, 9 rows, 20 characters')


def drawings(pool, stride, styling):
    """Build, run the batches and time; return True if all drawings match"""
    program = assemble(stride, styling)
    count = STYLED_BATCHES if styling else BATCHES
    runs = [batch((program, (stride, n, styling))) for n in range(count)]
    results = pool.map(verify, runs)
    for result in results:
        for line in result[2]:
            print(line)
    total, wrong = (sum(result[i] for result in results) for i in range(2))
    kind = 'styled' if styling else 'random'
    print(f'{stride} bytes: {total - wrong} of {total} {kind} drawings match the model', flush=True)
    if not wrong:
        timing(program, stride, styling)
    return not wrong


def main():
    good = True
    with Pool(4) as pool:
        for stride in WIDTHS:
            if not run.STYLED_ONLY:
                good = drawings(pool, stride, False) and good
            good = drawings(pool, stride, True) and good
    sys.exit(not good)


if __name__ == '__main__':
    main()
