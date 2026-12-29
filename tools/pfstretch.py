#!/usr/bin/env python3
"""Stretch a .pf font for color modes, such as the Atari's GRAPHICS 15: each pixel becomes 2 or 4 bits of one
color. pfstretch.py [--chars FIRST-LAST] BITS COLOR IN.pf OUT.pf

BITS is 2 or 4, and COLOR 1 to 3 or 1 to 15.
--chars keeps only those characters: a-z, or numbers, as in 0x20-0x5F."""
import argparse
import re

from pf7 import unpack          # the same for .pf: a glyph is rows of pixels


def select(first, glyphs, low, high):
    """Only the characters from low to high: the new first character and glyphs"""
    codes = [code for code in range(low, high + 1) if (code - first) & 255 < len(glyphs)]
    if not codes:
        raise SystemExit('the font has no characters in that range')
    empty = [[] for _ in glyphs[0]]
    return codes[0], [glyphs[(code - first) & 255] if (code - first) & 255 < len(glyphs) else empty
                      for code in range(codes[0], codes[-1] + 1)]


def stretch(glyphs, bits, color):
    """The glyphs with bits pixels for each one: color if it was set, else 0"""
    on = [color >> bit & 1 for bit in reversed(range(bits))]
    return [[[new for pixel in row for new in (on if pixel else [0] * bits)] for row in pixels]
            for pixels in glyphs]


def pack(height, first, ascent, glyphs):
    """The font as bytes, and its number of extra pieces and the most it can have.
    Glyphs that end the same share those pieces."""
    widths, columns = [], []
    extras = {}                 # (width byte, rows) -> number of the extra piece
    for code, pixels in enumerate(glyphs, first):
        width = len(pixels[0])
        if width > 255:
            raise SystemExit(f'character {code & 255} would be {width} pixels wide, at most 255: '
                             'leave it out with --chars')
        link = None
        for at in reversed(range(0, max(width, 1), 8)):     # from the end, to find equal ones
            data = bytes(sum(pixel << 7 - bit for bit, pixel in enumerate(row[at:at + 8]))
                         for row in pixels)
            size = width - at if link is None else 136 + link
            if at:
                link = extras.setdefault((size, data), len(extras))
        widths.append(size)
        columns.append(data)
    extra, most = len(extras), min(113, 255 - len(glyphs))
    if extra > most:
        raise SystemExit(f'too many wide characters: {extra} extra pieces needed, at most {most}: '
                         'keep fewer characters with --chars')
    widths += [size for size, _ in extras]
    columns += [data for _, data in extras]
    head = [height | (128 if extra else 0), first, len(glyphs), ascent] + [extra] * bool(extra)
    rows = bytes(column[row] for row in range(height) for column in columns)
    return bytes(head + widths) + rows, extra, most


def convert(font, bits, color, chars=None):
    """A .pf font's bytes stretched: the new bytes, characters, extra pieces and their limit"""
    height, first, ascent, glyphs = unpack(font)
    if chars:
        first, glyphs = select(first, glyphs, *chars)
    data, extra, most = pack(height, first, ascent, stretch(glyphs, bits, color))
    return data, len(glyphs), extra, most


def char_range(text):
    """'a-z' or '0x20-0x5F' as two character codes. One character stands for itself."""
    match = re.fullmatch(r'(0x[0-9a-fA-F]+|\d+|.)-(0x[0-9a-fA-F]+|\d+|.)', text)
    if match:
        low, high = (ord(end) if len(end) == 1 else int(end, 0) for end in match.groups())
        if low <= high <= 255:
            return low, high
    raise argparse.ArgumentTypeError(f'not a range of characters: {text}')


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--chars', type=char_range, metavar='FIRST-LAST')
    parser.add_argument('bits', type=int, choices=(2, 4), metavar='BITS')
    parser.add_argument('color', type=int, metavar='COLOR')
    parser.add_argument('source', metavar='IN.pf')
    parser.add_argument('target', metavar='OUT.pf')
    args = parser.parse_args()
    if not 1 <= args.color < 1 << args.bits:
        parser.error(f'COLOR must be 1 to {(1 << args.bits) - 1}')
    with open(args.source, 'rb') as source:
        font, count, extra, most = convert(source.read(), args.bits, args.color, args.chars)
    with open(args.target, 'wb') as target:
        target.write(font)
    print(f'{args.target}: {len(font)} bytes, {count} characters, '
          f'{extra} of {most} extra pieces')


if __name__ == '__main__':
    main()
