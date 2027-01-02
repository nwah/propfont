#!/usr/bin/env python3
"""Bake the run-time text styles, or wider letter spacing, into a .pf font:
pfstyle.py [--bold] [--italic] [--underline] [--strike] [--outline] [--dim] [--tracking N] IN.pf OUT.pf

The glyphs look as the library would draw them, for programs that draw plain text only.  See
docs/font-format.md.
"""
import argparse
import os
import sys
from collections import Counter

from pffixed import FontError, common_width, decode, encode, ink_extent

STYLES = ("bold", "italic", "underline", "strike", "outline", "dim")
DIGITS = range(48, 58)


def embolden(width, rows):
    return width + 1, [row << 1 | row for row in rows]


def outline_glyph(width, rows, pad):
    """The outline of a glyph, in a cell with room for it at the left and, if needed, right."""
    rows = [0] * pad + rows + [0] * pad
    extent = ink_extent(width, rows)
    if not extent:
        return width + 1, rows
    extra = int(extent[1] == width)
    width += 1 + extra
    padded = [0] + [row << extra for row in rows] + [0]
    return width, [(above | below | row << 1 | row >> 1) & ~row & (1 << width) - 1
                   for above, row, below in zip(padded, padded[1:], padded[2:])]


def usual_margin(glyphs):
    """The blank columns that most glyphs have at their left."""
    extents = [ink_extent(*glyph) for glyph in glyphs if glyph]
    return Counter(extent[0] for extent in extents if extent).most_common(1)[0][0]


def slant(width, rows, height, pad, margin):
    """Lean a glyph to the right, widening its cell as far as the lean needs."""
    leans = [max(0, (height - 1 - (at - pad)) // 3) for at in range(len(rows))]
    most = max(leans)
    canvas = width + most
    rows = [row << most - lean for row, lean in zip(rows, leans)]
    extent = ink_extent(canvas, rows)
    if not extent:
        return width, [0] * len(rows)
    left, right = extent
    # A glyph can't reach into the next one's cell, so the cell has to hold all of the lean.
    # Moving left first, into its own blank columns, keeps that widening small: all glyphs by
    # the usual margin, so that they stay as far apart, and by more if one is left.
    shift = max(min(margin, left), min(left - 1, right - width))
    new_width = max(width, right - shift)
    drop = canvas - shift - new_width
    return new_width, [row >> drop if drop >= 0 else row << -drop for row in rows]


def equalize(glyphs, original, first):
    """Give glyphs that lined up in the original font, all of them or the digits, one width."""
    common = common_width(original)
    if common is not None:
        group = [at for at, (width, _) in enumerate(original) if width == common]
    else:
        group = [(code - first) & 255 for code in DIGITS]
        if any(at >= len(original) for at in group):
            return
        widths = {original[at][0] for at in group}
        if len(widths) != 1 or 0 in widths:
            return
    widest = max(glyphs[at][0] for at in group)
    for at in group:
        width, rows = glyphs[at]
        glyphs[at] = widest, [row << widest - width for row in rows]


def style_font(data, bold=False, italic=False, underline=False, strike=False, outline=False,
               dim=False, tracking=0):
    """Return the .pf font `data` with the styles drawn into its glyphs, and `tracking` more blank
    columns at the right of each."""
    height, first, ascent, original = decode(data)
    pad = 1 if outline and height <= 14 else 0  # no room for the extra rows above 14
    glyphs = []
    for width, rows in original:
        if not width:
            glyphs.append(None)
            continue
        if bold:
            width, rows = embolden(width, rows)
        if outline:
            width, rows = outline_glyph(width, rows, pad)
        glyphs.append((width, rows))
    if italic and any(glyph and any(glyph[1]) for glyph in glyphs):
        margin = usual_margin(glyphs)
        glyphs = [glyph and slant(*glyph, height, pad, margin) for glyph in glyphs]

    equalize(glyphs, original, first)
    glyphs = [glyph and (glyph[0] + tracking, [row << tracking for row in glyph[1]]) for glyph in glyphs]

    for at, glyph in enumerate(glyphs):
        if glyph is None:
            continue
        width, rows = glyph
        full = (1 << width) - 1
        if strike:
            rows[pad + height // 2] = full
        if dim:
            # keeps the pixels where column + row - pad is odd; bit 0 is column width - 1
            checks = [sum(1 << width - 1 - column for column in range(width)
                          if (column + row) % 2 == 1) for row in (0, 1)]
            rows = [line & checks[(at_row - pad) % 2] for at_row, line in enumerate(rows)]
        if underline:
            # solid, as dots wouldn't line up from one letter to the next after an odd width
            rows[pad + height - 1] = full
        glyphs[at] = width, rows
    return encode(height + 2 * pad, first, ascent + pad, glyphs, share=True)


def main():
    parser = argparse.ArgumentParser(description="Bake text styles into a .pf font.")
    for style in STYLES:
        parser.add_argument("--" + style, action="store_true")
    parser.add_argument("--tracking", type=int, default=0, metavar="N",
                        help="pixels to add between letters")
    parser.add_argument("source", metavar="IN.pf")
    parser.add_argument("target", metavar="OUT.pf")
    args = parser.parse_args()
    styles = {style: getattr(args, style) for style in STYLES}
    if args.tracking < 0:
        parser.error("--tracking can't be negative")
    if not any(styles.values()) and not args.tracking:
        parser.error("give at least one style, or --tracking")
    try:
        with open(args.source, "rb") as source:
            data = style_font(source.read(), **styles, tracking=args.tracking)
        with open(args.target, "wb") as target:
            target.write(data)
    except (FontError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    name = os.path.basename(args.target)
    print(f"{name}: rows {data[0] & 127}, ascent {data[3]}, {len(data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
