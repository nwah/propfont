#!/usr/bin/env python3
"""Take the serifs off i and l, and the left column off j, in a proportional system font:
pfsans.py IN.pf OUT.pf

As PF_SYSTEM_SANS in pf_system.h does.  A font without lowercase stays the same, and so does an l
with a curved foot, like the ZX Spectrum's.
"""
import sys
from collections import Counter

from pffixed import decode, encode


def stem(rows):
    """Only the columns that most rows have, with a gap of 1."""
    usual = Counter(row for row in rows if row).most_common(1)[0][0]
    low = (usual & -usual).bit_length() - 1
    return usual.bit_length() - low + 1, [(row & usual) >> low << 1 for row in rows]


def sans(first, glyphs):
    glyphs = list(glyphs)
    i, j, l = (ord(letter) - first for letter in "ijl")
    if glyphs[i] == glyphs[ord("I") - first]:
        return glyphs
    glyphs[i] = stem(glyphs[i][1])
    width, rows = stem(glyphs[l][1])
    # a serif is beside the stem, and a curved foot goes on below it
    if all(new or not old for old, new in zip(glyphs[l][1], rows)):
        glyphs[l] = width, rows
    width, rows = glyphs[j]
    glyphs[j] = width - 1, [row & (1 << width - 1) - 1 for row in rows]
    return glyphs


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as source:
        height, first, ascent, glyphs = decode(source.read())
    with open(sys.argv[2], "wb") as output:
        output.write(encode(height, first, ascent, sans(first, glyphs)))


if __name__ == "__main__":
    main()
