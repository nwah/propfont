#!/usr/bin/env python3
"""Render TrueType and OpenType outline fonts to .pf fonts: font2pf.py [options] SIZE FILE...

SIZE is in pixels per em.  Characters 32-126 are drawn 1 bit per pixel, without antialiasing,
with the font's own advances and sidebearings (--fixed gives all characters the same width
instead).  FreeType hints for a monochrome target: it uses
the font's hinting instructions, or its autohinter for TrueType fonts that have none.
Writes NAME-SIZE.pf (NAME-VARIATION-SIZE.pf with --variation) for each FILE.
Needs Pillow 10.1 or later.  See docs/font-format.md.
"""
import argparse
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

from macfont import FontError, make_propfont
from pffixed import add_arguments, check_arguments, make_fixed

NOTDEF = "\U0010ffff"      # a noncharacter, so it always draws .notdef


def set_variation(font, wanted):
    """Select a named style, ignoring case, and return its name as the font spells it."""
    try:
        names = font.get_variation_names()
    except OSError as e:
        if str(e) != "invalid argument":
            raise
        raise FontError("not a variable font") from None
    decoded = [name.decode("utf-8", "replace") for name in names]
    for name, text in zip(names, decoded):
        if text.lower() == wanted.lower():
            font.set_variation_by_name(name)
            return text
    raise FontError(f"no variation {wanted!r}; there are: {', '.join(decoded)}")


def render(font, char, margin):
    """Return the advance, ink box relative to the origin (or None) and the inked image."""
    image = Image.new("1", (2 * margin, 2 * margin))
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    draw.text((margin, margin), char, fill=1, font=font, anchor="ls")
    # mono hinting can give a different advance, so ask for it in the same mode
    advance = round(font.getlength(char, mode="1"))
    box = image.getbbox()                    # the ink only, unlike font.getbbox()
    if not box:
        return advance, None, None
    return advance, tuple(edge - margin for edge in box), image.crop(box)


def read_glyphs(font, size):
    """Return the metrics and glyphs for make_propfont, and the missing characters."""
    margin = int(size * 4) + 8               # ink can fall outside the advance and the em
    notdef = render(font, NOTDEF, margin)
    drawn, missing = {}, []
    for char in map(chr, range(32, 127)):
        glyph = render(font, char, margin)
        if char != " " and glyph == notdef:  # Pillow has no access to the cmap
            missing.append(char)
        else:
            drawn[char] = glyph
    # not the space: in a font with none of these characters, it can draw .notdef
    if not any(box for char, (_, box, _) in drawn.items() if char != " "):
        raise FontError("none of the characters has any ink")
    boxes = [box for _, box, _ in drawn.values() if box]
    top = min(box[1] for box in boxes)
    height = max(box[3] for box in boxes) - top

    glyphs = []
    for char, (advance, box, ink) in drawn.items():
        x, width, pixels = 0, 0, b""
        if box:
            x, width = box[0], box[2] - box[0]
            cell = Image.new("1", (width, height))
            cell.paste(ink, (0, box[1] - top))
            pixels = cell.tobytes()          # rows packed MSB first
        glyphs.append({"code": ord(char), "char": char, "x": x, "width": width,
                       "row_bytes": (width + 7) // 8, "advance": advance, "pixels": pixels})
    return {"height": height, "ascent": min(max(-top, 0), height)}, glyphs, missing


def pixel_size(text):
    size = float(text)
    if not 0 < size <= 255:                  # also rejects nan
        raise argparse.ArgumentTypeError("must be over 0 and at most 255")
    return size


def main():
    parser = argparse.ArgumentParser(
        description="Render TrueType and OpenType outline fonts to .pf fonts.")
    parser.add_argument("-o", dest="outdir", metavar="DIR", default=".", help="output directory")
    parser.add_argument("--variation", metavar="NAME", help="named style of a variable font")
    add_arguments(parser)
    parser.add_argument("size", type=pixel_size, metavar="SIZE", help="pixels per em")
    parser.add_argument("files", nargs="+", metavar="FILE")
    args = parser.parse_intermixed_args()   # allow options among the files
    check_arguments(parser, args)

    used, status = set(), 0
    for path in args.files:
        try:
            # BASIC layout: Raqm would shape the text and could give unhinted advances
            font = ImageFont.truetype(path, args.size, layout_engine=ImageFont.Layout.BASIC)
            stem = [os.path.splitext(os.path.basename(path))[0]]
            if args.variation is not None:
                stem.append(set_variation(font, args.variation))
            metrics, glyphs, missing = read_glyphs(font, args.size)
            # make_propfont widens cells for overhanging ink: .pf has no negative bearings
            data = make_propfont(metrics, glyphs)
            if args.fixed:
                data = make_fixed(data, args.width)
            name = re.sub(r"[^A-Za-z0-9._-]", "_", "-".join(stem + [f"{args.size:g}"])) + ".pf"
            if name.lower() in used:       # macOS filesystems ignore case
                raise FontError(f"{name} was already written for another input")
            os.makedirs(args.outdir, exist_ok=True)
            target = os.path.join(args.outdir, name)
            with open(target, "wb") as f:
                f.write(data)
            used.add(name.lower())
            if missing:
                print(f"{path}: warning: no glyphs for {' '.join(missing)}", file=sys.stderr)
            advances = [args.width] if args.fixed else [glyph["advance"] for glyph in glyphs]
            print(f"{target}: rows {data[0] & 127}, ascent {data[3]}, "
                  f"widths {min(advances)}-{max(advances)}")
        except (FontError, OSError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
