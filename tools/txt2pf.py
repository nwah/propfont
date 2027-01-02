#!/usr/bin/env python3
"""Compile text drawings of fonts to .pf fonts:
txt2pf.py [-o DIR] FILE...

Writes NAME.pf for each NAME.txt.  A drawing looks like this:

    ; a line starting with a semicolon is a comment; blank lines are ignored
    rows 10
    ascent 8
    gap 1
    space 3

    glyphs A B C at 1
    ...#...  ####.  ..###.
    ..#.#..  #...#  .#...#

rows is the font height (1-16), ascent the rows above the baseline, gap the blank columns added
at the right of every drawn glyph (0-4) and space the total width of the space character.  All
four come before the first glyphs line.

"glyphs C1 C2 ... at N" starts a group of printable ASCII characters whose drawing begins at row
N, counted from 0.  Each following line has one cell of . (blank) and # (ink) per character.
See docs/font-format.md.
"""
import argparse
import os
import sys

from pffixed import FontError, encode

HEADER = {"rows": (1, 16), "ascent": (0, 16), "gap": (0, 4), "space": (1, 255)}
CODES = range(32, 127)


def parse_number(word, what, low, high, number):
    """Return `word` as a number from low to high."""
    if not (word.isascii() and word.isdigit() and low <= int(word) <= high):
        raise FontError(f"line {number}: {what} must be {low}-{high}, not {word!r}")
    return int(word)


def parse_header(words, header, number):
    """Add the value of a header line to `header`."""
    name = words[0]
    if name not in HEADER:
        raise FontError(f"line {number}: expected rows, ascent, gap, space or glyphs, "
                        f"not {name!r}")
    if name in header:
        raise FontError(f"line {number}: {name} is given twice")
    if len(words) != 2:
        raise FontError(f"line {number}: {name} needs one number")
    header[name] = parse_number(words[1], name, *HEADER[name], number)


def check_header(header, number):
    """Check that the header is complete and consistent."""
    missing = [name for name in HEADER if name not in header]
    if missing:
        raise FontError(f"line {number}: missing {', '.join(missing)}")
    if header["ascent"] > header["rows"]:
        raise FontError(f"line {number}: ascent {header['ascent']} is more than "
                        f"rows {header['rows']}")


def start_group(words, header, drawn, number):
    """Return the group that a glyphs line starts."""
    if len(words) < 4 or words[-2] != "at":
        raise FontError(f"line {number}: expected 'glyphs CHARACTER... at ROW'")
    characters = words[1:-2]
    row = parse_number(words[-1], "the row after 'at'", 0, header["rows"] - 1, number)
    for index, character in enumerate(characters):
        if len(character) != 1 or not "!" <= character <= "~":
            raise FontError(f"line {number}: {character!r} is not one printable ASCII character")
        if character in drawn or character in characters[:index]:
            raise FontError(f"line {number}: {character!r} is drawn twice")
    return {"characters": characters, "row": row, "line": number, "cells": []}


def add_drawing_line(group, cells, header, number):
    """Add one line of cells to the group."""
    characters = group["characters"]
    names = " ".join(characters)
    if cells[0] in HEADER:
        raise FontError(f"line {number}: {cells[0]} must come before the first glyphs line")
    if len(cells) != len(characters):
        raise FontError(f"line {number}: {len(cells)} cells for {len(characters)} characters "
                        f"({names})")
    if group["row"] + len(group["cells"]) >= header["rows"]:
        raise FontError(f"line {number}: drawing of {names} goes past the last row")
    for index, (character, cell) in enumerate(zip(characters, cells)):
        if cell.strip(".#"):
            raise FontError(f"line {number}: cell of {character!r} has characters "
                            f"other than . and #")
        if group["cells"] and len(cell) != len(group["cells"][0][index]):
            raise FontError(f"line {number}: cell of {character!r} is {len(cell)} wide, "
                            f"not {len(group['cells'][0][index])} as above")
        if len(cell) + header["gap"] > 255:
            raise FontError(f"line {number}: {character!r} is more than 255 pixels wide")
    group["cells"].append(cells)


def finish_group(group, header, drawn):
    """Add the (width, rows as ints) of each character of the group to `drawn`."""
    if not group["cells"]:
        raise FontError(f"line {group['line']}: no drawing for {' '.join(group['characters'])}")
    gap = header["gap"]
    for index, character in enumerate(group["characters"]):
        pixels = [0] * header["rows"]
        for row, cells in enumerate(group["cells"], group["row"]):
            pixels[row] = int(cells[index].replace(".", "0").replace("#", "1"), 2) << gap
        drawn[character] = len(group["cells"][0][index]) + gap, pixels


def compile_font(text):
    """Return the .pf data for a text drawing, and the missing characters."""
    header, drawn, group, number = {}, {}, None, 0
    for number, line in enumerate(text.splitlines(), 1):
        words = line.split()
        if not words or words[0].startswith(";"):
            continue
        if words[0] == "glyphs":
            if group:
                finish_group(group, header, drawn)
            else:
                check_header(header, number)
            group = start_group(words, header, drawn, number)
        elif group:
            add_drawing_line(group, words, header, number)
        else:
            parse_header(words, header, number)
    if not group:
        check_header(header, number)
        raise FontError(f"line {number}: no glyphs")
    finish_group(group, header, drawn)

    drawn[" "] = header["space"], [0] * header["rows"]
    glyphs = [drawn.get(chr(code)) for code in CODES]
    missing = [chr(code) for code in CODES if chr(code) not in drawn]
    data = encode(header["rows"], CODES.start, header["ascent"], glyphs, share=True)
    return data, missing


def main():
    parser = argparse.ArgumentParser(description="Compile text drawings of fonts to .pf fonts.")
    parser.add_argument("-o", dest="outdir", metavar="DIR", default=".", help="output directory")
    parser.add_argument("files", nargs="+", metavar="FILE")
    args = parser.parse_args()
    status = 0
    for path in args.files:
        try:
            with open(path, encoding="utf-8") as source:
                data, missing = compile_font(source.read())
            if missing:
                print(f"{path}: warning: no glyphs for {' '.join(missing)}", file=sys.stderr)
            name = os.path.splitext(os.path.basename(path))[0] + ".pf"
            os.makedirs(args.outdir, exist_ok=True)
            with open(os.path.join(args.outdir, name), "wb") as target:
                target.write(data)
            print(f"{name}: rows {data[0] & 127}, ascent {data[3]}, {len(data)} bytes")
        except (FontError, OSError, ValueError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
