#!/usr/bin/env python3
"""Convert BDF bitmap fonts, such as those of the X Window System, to .pf fonts:
bdf2pf.py [options] FILE...

Nothing is rendered: the pixels are the font's own.  Takes printable ASCII and writes NAME.pf.
--fixed gives all characters the same width.
Needs Pillow 10.1 or later.  See docs/font-format.md.
"""
import argparse
import os
import sys

from macfont import FontError, make_propfont
from pffixed import add_arguments, check_arguments, make_fixed


def read_bdf(path):
    """Return {code: (advance, x, y of the bottom, width, rows as ints)}"""
    glyphs, rows, code = {}, None, None
    with open(path, encoding="latin-1") as source:
        for line in source:
            word, *values = line.split() or [""]
            if word == "ENCODING":
                code = int(values[0])
            elif word == "DWIDTH":
                advance = int(values[0])
            elif word == "BBX":
                width, _, x, y = map(int, values)
            elif word == "BITMAP":
                rows = []
            elif word == "ENDCHAR":
                if code >= 0:
                    glyphs[code] = advance, x, y, width, rows
                rows = None
            elif rows is not None:
                rows.append(int(word, 16) >> len(word) * 4 - width)
    if not glyphs:
        raise FontError("not a BDF font")
    return glyphs


def pick(font, codes):
    """Return the metrics and glyphs for make_propfont, and the missing characters"""
    chosen = {code: font[code] for code in codes if code in font}
    inked = [(y, y + len(rows)) for _, _, y, _, rows in chosen.values() if any(rows)]
    if not inked:
        raise FontError("none of the characters")
    bottom, top = min(y for y, _ in inked), max(y for _, y in inked)
    glyphs = []
    for code, (advance, x, y, width, rows) in chosen.items():
        size = (width + 7) // 8
        cell = [0] * (top - bottom)
        if any(rows):
            cell[top - y - len(rows):top - y] = rows
        else:
            x = width = size = 0
        glyphs.append({"code": code, "char": chr(code), "x": x, "width": width,
                       "row_bytes": size, "advance": advance,
                       "pixels": b"".join((row << size * 8 - width).to_bytes(size, "big")
                                          for row in cell)})
    missing = [chr(code) for code in codes if code not in chosen]
    return {"height": top - bottom, "ascent": min(max(top, 0), top - bottom)}, glyphs, missing


def main():
    parser = argparse.ArgumentParser(description="Convert BDF bitmap fonts to .pf fonts.")
    parser.add_argument("-o", dest="outdir", metavar="DIR", default=".", help="output directory")
    add_arguments(parser)
    parser.add_argument("files", nargs="+", metavar="FILE")
    args = parser.parse_args()
    check_arguments(parser, args)
    status = 0
    for path in args.files:
        try:
            font = read_bdf(path)
            metrics, glyphs, missing = pick(font, range(32, 127))
            if missing:
                print(f"{path}: warning: no glyphs for {' '.join(missing)}", file=sys.stderr)
            data = make_propfont(metrics, glyphs)
            if args.fixed:
                data = make_fixed(data, args.width)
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
