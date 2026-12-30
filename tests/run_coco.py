#!/usr/bin/env python3
"""Draw random strings with the CoCo library in XRoar and compare the whole screen with a
plain model; then time typical text. Then the same for the styled text of pf_style,
and both after pf_set_fixed.
Usage: run_coco.py [--styled] [--tables=0] [seed]
(--styled: only the styled part; --tables=0: without the shift tables)"""
import contextlib
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from multiprocessing import Lock, Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools')]
import run                      # font(), font_bytes(); run.rnd is our generator
import run_msx                  # model(), width(), serialise(), make_batch()
from pfcol import columns

SOURCES = 'tests/coco_driver.asm', 'src/cmoc/propfont.asm'      # relative: see assemble()
TABLES = [] if run.TABLES == '4' else ['-DPF_TABLES=' + run.TABLES]
BUILD = os.path.relpath(run.out, ROOT) + '/coco'
STYLE_SOURCE = 'src/cmoc/pf_style.asm'
OUT = run.out
XROAR = '/Applications/XRoar/XRoar.app/Contents/MacOS/xroar'
BASE, MOST = 0x5E00, 0x1F00             # cases.bin and its largest size
SIZE = 6144                             # the screen
BATCHES = run_msx.BATCHES
STYLED_BATCHES = run_msx.STYLED_BATCHES
CLOCK = 894886                          # Hz
FIELD = 262 * 57                        # CPU cycles in a video field
FIELDS = 256                            # how long the driver times for
SECONDS = 60                            # emulated time of a run, boot included
LINK_SCRIPT = '''section start load 2800
section code
section rodata
section rwdata
section bss,bss
entry start
'''
rnd = run.rnd
# XRoar stops sending to the Becker port part way through when another XRoar is running at the
# same time, so the pool's processes share a lock and only the models run side by side
emulator_lock = contextlib.nullcontext()


def set_lock(lock):
    """Give a process of the pool the lock that they all share"""
    global emulator_lock
    emulator_lock = lock


def address(px, py):
    """The byte of pixel (px, py), counted from the start of the screen"""
    return py * 32 + (px >> 3)


def segments(binary):
    """Split a DECB binary into [(address, data)] and its trailer"""
    found, at = [], 0
    while binary[at] == 0:
        length = int.from_bytes(binary[at + 1:at + 3], 'big')
        start = int.from_bytes(binary[at + 3:at + 5], 'big')
        found.append((start, binary[at + 5:at + 5 + length]))
        at += 5 + length
    assert binary[at] == 0xFF and len(binary) == at + 5, 'not a DECB binary'
    return found, binary[at:]


def assemble(styling=False, fixed=False):
    """Build the driver and the library once; return the program.
    Paths are relative to ROOT, the only directory the defoogi container sees."""
    tool = [] if shutil.which('lwasm') else ['defoogi']
    directory = BUILD + ('-styled' if styling else '') + ('-fixed' if fixed else '')
    sources = SOURCES + (STYLE_SOURCE,) if styling else SOURCES
    defines = (['-DSTYLED=1'] if styling else []) + (['-DSETFIXED=1'] if fixed else [])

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
        assert int(start, 16) + int(length, 16) <= BASE, f'section {name} runs into cases.bin'
    with open(f'{ROOT}/{directory}/driver.bin', 'rb') as source:
        program = source.read()
    for start, data in segments(program)[0]:
        assert start + len(data) <= BASE, 'the program runs into cases.bin'
    return program


def with_cases(program, data):
    """The program with cases.bin added as one more segment at BASE"""
    assert len(data) <= MOST, 'cases.bin is too long'
    trailer = segments(program)[1]
    header = b'\0' + len(data).to_bytes(2, 'big') + BASE.to_bytes(2, 'big')
    return program[:-len(trailer)] + header + data + trailer


def emulate(program, data, name):
    """Run the program with cases.bin in XRoar; return all that comes out of the Becker port,
    which includes a few bytes that HDB-DOS sends at boot. XRoar's exit status means nothing."""
    work = os.path.join(OUT, name)
    os.makedirs(work, exist_ok=True)
    with open(work + '/test.bin', 'wb') as target:
        target.write(with_cases(program, data))
    received = bytearray()
    with socket.socket() as server, open(work + '/xroar.log', 'wb') as log:
        server.bind(('127.0.0.1', 0))
        server.listen(1)
        server.settimeout(30)
        emulator = subprocess.Popen(
            [XROAR, '-c', '/dev/null', '-default-machine', 'coco2bus', '-bas', 'bas13.rom',
             '-extbas', 'extbas11.rom', '-ram', '64', '-machine-cart', 'becker', '-becker',
             '-becker-ip', '127.0.0.1', '-becker-port', str(server.getsockname()[1]),
             '-ui', 'null', '-ao', 'null', '-no-ratelimit', '-run', 'test.bin',
             '-timeout', str(SECONDS)],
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
            emulator.wait(timeout=10)
        except (socket.timeout, subprocess.TimeoutExpired):
            print(f'{name}: XRoar timed out (see {work}/xroar.log)')
        finally:
            if emulator.poll() is None:
                emulator.kill()             # it ignores SIGTERM
                emulator.wait()
    return bytes(received)


def check(cases, font, output):
    """Return [(case number, what differs)] and the number of bytes before the first dump.
    Carries on from the actual screen."""
    screen, bad = run_msx.initial(), []
    boot = len(output) - len(cases) * (SIZE + 2)
    if boot < 0:
        what = f'no dump: {len(output)} bytes received, want {len(cases) * (SIZE + 2)}'
        return [(index, what) for index in range(len(cases))], None
    dumps = output[boot:]
    for index, case in enumerate(cases):
        got = dumps[index * (SIZE + 2):(index + 1) * (SIZE + 2)]
        run_msx.model(case, font, screen, address)
        width = run_msx.width(case, font)
        want = bytes(screen) + width.to_bytes(2, 'little')
        if got == want:
            continue
        wrong = [at for at in range(SIZE) if got[at] != want[at]]
        if not wrong:
            what = f'width {int.from_bytes(got[SIZE:], "little")}, want {width}'
        else:
            at = wrong[0]
            bit = 8 - (got[at] ^ want[at]).bit_length()
            what = (f'pixel x={at % 32 * 8 + bit} y={at // 32} is {got[at] >> 7 - bit & 1}, '
                    f'{len(wrong)} bytes differ')
        bad.append((index, what))
        screen = bytearray(got[:SIZE])
    return bad, boot


def random_batch(job):
    batch, program, styling, pitch = job
    font, wide, cases, data = run_msx.make_batch(batch, BASE, MOST, styling, pitch)
    with emulator_lock:
        output = emulate(program, data, ('coco-s' if styling else 'coco') + str(batch)
                         + (f'-fixed{pitch}' if pitch else ''))
    bad, boot = check(cases, font, output)
    label = f's{batch}' if styling else batch
    lines = []
    for index, what in bad[:3]:
        case = cases[index]
        style = f' style {case[0] >> 3},' if styling else ''
        lines.append(f"FAIL batch {label} case {index}: mode,l,r,t,b,x,y={(case[0] & 7,) + case[1:7]} "
                     f"{len(case[7])} chars,{style} height {font['h']} wide {wide}: {what}")
    return len(cases), len(bad), lines, boot


def timing(program, boot, styling=False):
    """The same texts, fonts and position as in run_zx.py. boot is the number of bytes
    that come before the driver's own."""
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
        case = (mode, 0, run_msx.W, 0, run_msx.H, 3, 8, string)
        data = bytearray(run_msx.serialise([case], columns(bytes(run.font_bytes(face))), BASE))
        data[2] = 0                     # a count of 0: a timing run
        output = emulate(program, bytes(data), 'coco-time-s' if styling else 'coco-time')
        assert len(output) == boot + 2, f'timing: {len(output)} bytes received, want {boot + 2}'
        draws = int.from_bytes(output[-2:], 'big')
        assert draws, 'timing: nothing was drawn'
        return FIELDS * FIELD / draws

    def report(name, mode, string, face, what):
        width = run_msx.width((mode, 0, 0, 0, 0, 0, 0, string), face)
        assert 3 + width <= run_msx.W, f'{what}: the text is {width} pixels wide'
        each = (cycles(mode, string, face) - cycles(mode, b'', face)) / len(string)
        print(f'{name:7} {each:5.0f} cycles a character, {CLOCK / each:5.0f} a second ({what})')

    narrow = font(9, [usual[i % 16] for i in range(96)])
    if styling:
        short = text[:36]
        tall = font(11, narrow['w'])
        for name, style, face in (('bold', 1, narrow), ('italic', 2, narrow), ('b+i', 3, narrow),
                                  ('under', 4, narrow), ('strike', 8, narrow),
                                  ('outline', 16, narrow), ('dim', 32, narrow), ('b+i', 3, tall)):
            report(name, 1 | style << 3, short, face, f"{face['h']} rows, {len(short)} characters")
        return
    for name, mode in ('OR', 0), ('COPY', 1), ('INVERT', 2), ('XOR', 3), ('ERASE', 4):
        report(name, mode, text[:46], narrow, '9 rows, 46 characters')
    for height in 8, 11, 16:
        report('COPY', 1, text[:46], font(height, narrow['w']), f'{height} rows, 46 characters')
    report('COPY', 1, text[:20], font(9, [12] * 96), '12 pixels wide, 9 rows, 20 characters')


def drawings(styling, batches, fixed=False):
    """Build, run the batches and time; return the number of wrong drawings"""
    program = assemble(styling, fixed)
    with Pool(4, set_lock, (Lock(),)) as pool:
        results = pool.map(random_batch,
                           [(batch, program, styling, fixed and run.PITCHES[batch]) for batch in range(batches)])
    for result in results:
        for line in result[2]:
            print(line)
    total, wrong = (sum(result[i] for result in results) for i in range(2))
    kind = 'styled' if styling else 'random'
    print(f'{total - wrong} of {total} {kind} drawings{" after pf_set_fixed" if fixed else ""} match the model', flush=True)
    boots = {result[3] for result in results if result[3] is not None}
    if len(boots) != 1:
        print(f'FAIL: cannot tell how many bytes come before the driver\'s: {sorted(boots)}')
        sys.exit(1)
    if not fixed:
        timing(program, boots.pop(), styling)
    return wrong


def main():
    wrong = 0 if run.STYLED_ONLY else drawings(False, BATCHES)
    wrong += drawings(True, STYLED_BATCHES)
    for styling in [True] if run.STYLED_ONLY else [False, True]:
        wrong += drawings(styling, 4, True)
    sys.exit(wrong > 0)


if __name__ == '__main__':
    main()
