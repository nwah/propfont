#!/usr/bin/env python3
"""Put an ASCII .pf font into the order of the PETSCII codes that cc65 puts in C64 strings:
pfpet.py IN.pf OUT.pf"""
import sys

FIRST, COUNT = 0xA4, 187        # $A4-$FF, then round to $5E


def ascii_to_petscii():
    """The PETSCII code of each printable ASCII character, as cc65 translates them"""
    codes = {char: char for char in [*range(0x20, 0x41), *b'[]^']}
    codes.update((char, char - 0x20) for char in range(ord('a'), ord('z') + 1))
    codes.update((char, char + 0x80) for char in range(ord('A'), ord('Z') + 1))
    codes.update(zip(b'\\_`{|}~', [0xBF, 0xA4, 0xAD, 0xB3, 0xDD, 0xAB, 0xB1]))
    return codes


PETSCII = ascii_to_petscii()


def petscii(pf):
    """The bytes of a font in PETSCII order, from those of one in ASCII order"""
    height, first, count, ascent = pf[0] & 127, *pf[1:4]
    head, columns = (5, count + pf[4]) if pf[0] & 128 else (4, count)
    widths, data = pf[head:head + columns], pf[head + columns:]
    # for each new glyph, the source glyph, if the font has it
    glyphs = [None] * COUNT
    for char, code in PETSCII.items():
        glyph = (char - first) & 255
        if glyph < count:
            glyphs[(code - FIRST) & 255] = glyph
    if all(glyph is None for glyph in glyphs):
        raise SystemExit('no characters to convert')
    new_widths = [0 if glyph is None else widths[glyph] for glyph in glyphs]
    extras = []                 # source columns of the extra pieces still in use
    for at, width in enumerate(new_widths[:]):
        while width >= 128:     # follow the chain, giving the pieces new numbers
            column = count + width - 136
            width = widths[column]
            new_widths[at] = 136 + len(extras)
            at = len(new_widths)
            new_widths.append(width)
            extras.append(column)
    extra = len(extras)
    if extra > 113 or COUNT + extra > 255:
        raise SystemExit('too many wide glyphs')
    header = [height | (128 if extra else 0), FIRST, COUNT, ascent] + [extra] * bool(extra)
    rows = [0 if column is None else data[row * columns + column]
            for row in range(height) for column in glyphs + extras]
    return bytes(header + new_widths + rows)


if __name__ == '__main__':
    with open(sys.argv[1], 'rb') as source:
        font = petscii(source.read())
    with open(sys.argv[2], 'wb') as target:
        target.write(font)
