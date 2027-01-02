#!/usr/bin/env python3
"""Make fonts/system from the machines' own ROMs: systemfonts.py [-o DIR] NAME=FILE...

For each NAME it writes NAME-8.pf (proportional) and NAME-Fixed-8.pf (the machine's cell
width), where 8 is the number of rows in the font.  The NAMEs and their FILEs are:
  Atari    XL/XE ROM (16K) or 400/800 OS ROM (10K)
  AppleII  character generator (2K)
  AppleIIe enhanced IIe video ROM (4K)
  C64      character ROM (4K)
  MSX      BIOS ROM
  ZXSpectrum  ROM (16K)
  Adam     768-byte character set, 32-127
  CoCo, CoCo2B  mc6847.cpp of MAME 0.200
  CoCo3    ROM (32K)
"""
import argparse
import os
import re
import sys

import fixed2pf
import pffixed
from pffixed import FontError
from pfpet import PETSCII

CODES = fixed2pf.CODES
# cells 0-31 are codes 64-95 and cells 32-63 are codes 32-63
CAPITALS = {code: code % 64 for code in range(32, 96)}
LOWER = range(ord("a"), ord("z") + 1)


def check(data, size, what):
    if len(data) != size:
        raise FontError(f"not {what} ({size} bytes)")


def add_lowercase(glyphs):
    """Show capitals for a-z, so that lowercase text isn't invisible."""
    return {**glyphs, **{code: glyphs[code - 32] for code in LOWER}}


def read_atari(data):
    start = {16384: 0x2000, 10240: 0x800}.get(len(data))
    if start is None:
        raise FontError("not an Atari XL/XE or 400/800 OS ROM (16384 or 10240 bytes)")
    return 8, fixed2pf.cut(data, fixed2pf.ATARI, start=start)


def read_apple2(data):
    check(data, 2048, "an Apple II character generator")
    glyphs = {code: bytes(row << 1 & 0xFE for row in rows)
              for code, rows in fixed2pf.cut(data, CAPITALS).items()}
    return 8, add_lowercase(glyphs)


def read_apple2e(data):
    check(data, 4096, "an Apple IIe video ROM")
    table = {code: code | 0x80 for code in CODES}
    # active low, with the leftmost pixel in bit 0
    return 8, {code: bytes(sum(0x80 >> bit for bit in range(7) if not row >> bit & 1)
                           for row in rows)
               for code, rows in fixed2pf.cut(data, table).items()}


def screen_code(petscii):
    if 0x40 <= petscii < 0x60:
        return petscii & 0x1F
    if 0xA4 <= petscii < 0xC0:
        return petscii ^ 0xC0
    if petscii >= 0xC0:
        return petscii & 0x7F
    return petscii


def read_c64(data):
    check(data, 4096, "a C64 character ROM")
    table = {code: screen_code(petscii) for code, petscii in PETSCII.items()}
    return 8, fixed2pf.cut(data, table, start=2048)      # the lowercase set


def read_msx(data):
    start = int.from_bytes(data[4:6], "little")
    if len(data) < 16384 or start + 2048 > len(data):
        raise FontError("not an MSX BIOS ROM")
    return 8, fixed2pf.cut(data, {code: code for code in CODES}, start=start)


def read_spectrum(data):
    check(data, 16384, "a ZX Spectrum ROM")
    return 8, fixed2pf.cut(data, {code: code - 32 for code in CODES}, start=0x3D00)


def read_adam(data):
    check(data, 768, "a Coleco Adam character set")
    return 8, fixed2pf.cut(data, {code: code - 32 for code in CODES})


def mame_array(data, name):
    """The 96 cells of 12 bytes of a font array in mc6847.cpp."""
    source = re.sub(rb"//[^\n]*|/\*.*?\*/", b"", data, flags=re.DOTALL)
    found = re.search(rb"::" + name.encode() + rb"\[\]\s*=\s*\{(.*?)\}", source, re.DOTALL)
    if not found:
        raise FontError(f"not MAME's mc6847.cpp: no {name}")
    cells = bytes(int(value, 16) for value in re.findall(rb"0x([0-9A-Fa-f]{2})\b", found[1]))
    check(cells, 96 * 12, f"MAME's {name}")
    return cells


def read_coco(data):
    cells = mame_array(data, "ntsc_square_fontdata8x12")
    return 12, add_lowercase(fixed2pf.cut(cells, CAPITALS, 12))


def read_coco2b(data):
    cells = mame_array(data, "ntsc_round_fontdata8x12")
    table = {**CAPITALS, **{code: code - 32 for code in range(96, 128)}}
    return 12, fixed2pf.cut(cells, table, 12)


def read_coco3(data):
    check(data, 32768, "a CoCo 3 ROM")
    return 8, fixed2pf.cut(data, {code: code - 32 for code in CODES}, start=0x709D)


READERS = {"Atari": read_atari, "AppleII": read_apple2, "AppleIIe": read_apple2e,
           "C64": read_c64, "MSX": read_msx, "ZXSpectrum": read_spectrum, "Adam": read_adam,
           "CoCo": read_coco, "CoCo2B": read_coco2b, "CoCo3": read_coco3}
# cell widths other than 8
CELL_WIDTHS = {"AppleII": 7, "AppleIIe": 7}


def proportional(height, glyphs):
    """Like make_propfont, but glyphs using all 8 columns get no gap, as pf_from_charset does."""
    data, _ = fixed2pf.make_propfont(height, glyphs)
    height, first, ascent, decoded = pffixed.decode(data)
    decoded = [(8, [row >> 1 for row in rows]) if width == 9 else (width, rows)
               for width, rows in decoded]
    return pffixed.encode(height, first, ascent, decoded)


def fixed(height, glyphs, width):
    data, _ = fixed2pf.make_propfont(height, glyphs, trim=False)
    return data if width == 8 else pffixed.make_fixed(data, width)


def main():
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description="Make fonts from the machines' own ROMs.")
    parser.add_argument("-o", dest="outdir", metavar="DIR",
                        default=os.path.join(repo, "fonts", "system"),
                        help="output directory (default fonts/system in the repository)")
    parser.add_argument("roms", nargs="+", metavar="NAME=FILE",
                        help="NAME is one of " + ", ".join(READERS))
    args = parser.parse_intermixed_args()

    status = 0
    for arg in args.roms:
        name, _, path = arg.partition("=")
        try:
            if name not in READERS or not path:
                raise FontError(f"expected NAME=FILE, with NAME one of {', '.join(READERS)}")
            with open(path, "rb") as f:
                height, glyphs = fixed2pf.trim_rows(*READERS[name](f.read()))
            fonts = {f"{name}-{height}.pf": proportional(height, glyphs),
                     f"{name}-Fixed-{height}.pf":
                         fixed(height, glyphs, CELL_WIDTHS.get(name, 8))}
            os.makedirs(args.outdir, exist_ok=True)
            for filename, data in fonts.items():
                target = os.path.join(args.outdir, filename)
                with open(target, "wb") as f:
                    f.write(data)
                print(f"{target}: {len(data)} bytes")
        except (FontError, OSError) as e:
            print(f"{arg}: {e}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
