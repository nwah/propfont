#!/usr/bin/env python3
"""Make proportional .pf fonts from fixed-width 8-pixel-wide ones: fixed2pf.py [options] FILE...

Each glyph loses the blank columns on its left and right, then gets the same gap on the right.
With --fixed, glyphs aren't trimmed, and all characters get the same width instead.
The input, told apart by its contents, is one of:
  BBC Micro VDU 23 codes, 10 bytes a character
  Amstrad CPC BASIC with SYMBOL commands
  PSF1 or PSF2, 8 pixels wide, up to 16 rows
  CoCoVGA .CHR, 12 rows
  ZX Spectrum (768 bytes), Atari (1024) or MSX and PC (2048)
  C64 .64c (2050 bytes; with "upper" as a word of the file name, it has no lowercase)
  C64 character ROM (4096)
Rows that are blank in every glyph are dropped while the height is over 8.  Writes NAME.pf
for each FILE, characters 32-127.  See docs/font-format.md.
"""
import argparse
import os
import re
import struct
import sys

from pffixed import FontError, add_arguments, check_arguments, make_fixed

FIRST, COUNT = 32, 96
CODES = range(FIRST, FIRST + COUNT)

# {character code: cell in the file} where the file isn't in ASCII order
ASCII = {code: code for code in CODES}
# screen-code order: 64-95 are graphics, and 96-127 are at their ASCII codes
ATARI = {code: code - 32 if code < 96 else code for code in CODES}
# cells 32-63 are inverse video
COCO = {code: code + 64 if code < 64 else code if code < 96 else code - 96 for code in CODES}
# C64 screen codes; the other punctuation doesn't exist there
_C64 = {**{code: code for code in range(32, 64)}, ord("@"): 0, ord("["): 27, ord("]"): 29}
C64_UPPER = {**_C64, **{code: code - 64 for code in range(65, 91)}}
C64_BOTH = {**_C64, **{code: code for code in range(65, 91)},
            **{code: code - 96 for code in range(97, 123)}}


def cut(data, table, height=8, start=0):
    """{code: rows} for glyphs stored one after another from start."""
    return {code: data[start + cell * height:start + (cell + 1) * height]
            for code, cell in table.items()}


def read_psf(data):
    if data.startswith(b"\x36\x04") and len(data) >= 4:
        start, length, height = 4, 512 if data[2] & 1 else 256, data[3]
        charsize, width = height, 8
    elif len(data) >= 32:
        start, _flags, length, charsize, height, width = struct.unpack_from("<6I", data, 8)
    else:
        raise FontError("truncated PSF font")
    if width != 8:
        raise FontError(f"PSF font is {width} pixels wide, only 8 is supported")
    if not 1 <= height <= 16:
        raise FontError(f"PSF font is {height} rows high, only 1-16 are supported")
    if charsize != height:
        raise FontError("damaged PSF header")
    if len(data) < start + length * charsize:
        raise FontError("truncated PSF font")
    table = {code: code for code in CODES if code < length}
    return height, cut(data, table, height, start)


def read_cells(data, filename):
    """Return the cell height and {code: rows} of whichever format data is."""
    if data and len(data) % 10 == 0 and all(byte == 23 for byte in data[::10]):
        glyphs = {data[at + 1]: data[at + 2:at + 10]
                  for at in range(0, len(data), 10) if data[at + 1] in CODES}
        if not glyphs:
            raise FontError("no VDU 23 codes for characters 32-127")
        return 8, glyphs
    symbols = re.findall(rb"SYMBOL\s+(\d+)((?:\s*,\s*\d+){8})", data, re.IGNORECASE)
    if symbols:
        glyphs = {}
        for code, values in symbols:
            rows = [int(value) for value in values.split(b",")[1:]]
            if max(rows) > 255:
                raise FontError("SYMBOL value over 255")
            if int(code) in CODES:
                glyphs[int(code)] = bytes(rows)
        if not glyphs:
            raise FontError("no SYMBOL commands for characters 32-127")
        return 8, glyphs
    if data.startswith((b"\x36\x04", b"\x72\xb5\x4a\x86")):
        return read_psf(data)
    if (len(data) == 3082 and data.startswith(b"\x00\x0c\x00\x0e\x00")
            and data.endswith(b"\xff\x00\x00\x00\x00")):
        return 12, cut(data, COCO, 12, 5)
    if len(data) in (768, 1024, 2048):
        table = {768: {code: code - 32 for code in CODES}, 1024: ATARI, 2048: ASCII}[len(data)]
        return 8, cut(data, table)
    if len(data) == 2050:
        upper = "upper" in re.split(r"[. _-]", filename.lower())
        return 8, cut(data, C64_UPPER if upper else C64_BOTH, start=2)
    if len(data) == 4096:
        # the both-cases half has at 65-90 the capitals that the other one has at 1-26
        for both, other in ((0, 2048), (2048, 0)):
            if data[both + 65 * 8:both + 91 * 8] == data[other + 8:other + 27 * 8]:
                return 8, cut(data, C64_BOTH, start=both)
    raise FontError("not a font format this tool knows")


def read_glyphs(data, filename):
    """Return the height and {code: rows as bytes, bit 7 leftmost} for codes 32-127."""
    return trim_rows(*read_cells(data, filename))


def trim_rows(height, glyphs):
    """Return the height and glyphs without the rows that pad every glyph, if over 8."""
    inked = [y for rows in glyphs.values() for y, row in enumerate(rows) if row]
    if not inked:
        raise FontError("all the characters are blank")
    # drop padding rows, top first, but not below 8
    top = min(min(inked), max(height - 8, 0))
    height -= top
    height -= min(height - 1 - (max(inked) - top), max(height - 8, 0))
    return height, {code: rows[top:top + height] for code, rows in glyphs.items()}


def make_propfont(height, glyphs, gap=1, space=4, trim=True):
    """Return the .pf data and the widths of the glyphs that have ink.

    Without trim, the glyphs and the space stay 8 wide, and gap and space are ignored.
    """
    widths, columns, inked = [], [], []
    extra_widths, extra_columns = [], []      # second pieces of glyphs wider than 8
    for code in range(FIRST, FIRST + COUNT):
        rows = glyphs.get(code, bytes(height))
        ink = 0
        for row in rows:
            ink |= row
        width = space if code == 32 else 0
        if not trim:
            width = 8 if ink or code == 32 else 0
        elif ink:
            shift = 8 - ink.bit_length()
            rows = bytes(row << shift for row in rows)
            ink <<= shift
            # no gap after the underscore, so that a row of them joins up
            width = 9 - (ink & -ink).bit_length() + (0 if code == ord("_") else gap)
        if ink:
            inked.append(width)
        if width > 8:
            widths.append(136 + len(extra_widths))
            extra_widths.append(width - 8)
            extra_columns.append(bytes(height))       # all the ink is in the first piece
        else:
            widths.append(width)
        columns.append(rows)

    lowest = [row for row, pixels in enumerate(glyphs.get(ord("H"), b"")) if pixels]
    ascent = lowest[-1] + 1 if lowest else height - 1
    extra = len(extra_widths)
    header = [height | (128 if extra else 0), FIRST, COUNT, ascent] + [extra] * bool(extra)
    lines = b"".join(bytes(line) for line in zip(*columns, *extra_columns))
    return bytes(header + widths + extra_widths) + lines, inked


def main():
    parser = argparse.ArgumentParser(
        description="Make proportional .pf fonts from fixed-width 8-pixel-wide ones "
                    "(Spectrum, Atari, BBC, CPC, C64, CoCoVGA, MSX, PC and PSF).")
    parser.add_argument("-o", dest="outdir", metavar="DIR", default=".", help="output directory")
    parser.add_argument("--gap", type=int, choices=range(5), default=1, metavar="N",
                        help="blank columns right of each glyph, 0-4 (default 1); "
                             "no effect with --fixed")
    parser.add_argument("--space", type=int, choices=range(1, 17), default=4, metavar="N",
                        help="width of the space, 1-16 (default 4); no effect with --fixed")
    add_arguments(parser)
    parser.add_argument("files", nargs="+", metavar="FILE")
    args = parser.parse_intermixed_args()   # allow options among the files
    check_arguments(parser, args)

    used, status = set(), 0
    for path in args.files:
        try:
            with open(path, "rb") as f:
                height, glyphs = read_glyphs(f.read(), os.path.basename(path))
            data, inked = make_propfont(height, glyphs, args.gap, args.space, not args.fixed)
            if args.fixed:
                data, inked = make_fixed(data, args.width), [args.width]
            stem = os.path.splitext(os.path.basename(path))[0]
            name = re.sub(r"[^A-Za-z0-9._-]", "_", stem) + ".pf"
            if name.lower() in used:       # macOS filesystems ignore case
                raise FontError(f"{name} was already written for another input")
            os.makedirs(args.outdir, exist_ok=True)
            target = os.path.join(args.outdir, name)
            with open(target, "wb") as f:
                f.write(data)
            used.add(name.lower())
            print(f"{target}: widths {min(inked)}-{max(inked)}")
        except (FontError, OSError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
