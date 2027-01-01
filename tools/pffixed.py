"""Give every character of a .pf font the same width, for the --fixed option of the tools that
make fonts.  See docs/font-format.md.
"""
from collections import Counter


class FontError(Exception):
    pass


def decode(data):
    """Return the height, first code, ascent and (width, rows as ints) of each glyph."""
    height, first, count, ascent = data[0] & 127, *data[1:4]
    head, columns = (5, count + data[4]) if data[0] & 128 else (4, count)
    widths, rows = data[head:head + columns], data[head + columns:]
    glyphs = []
    for column in range(count):
        width, pixels = 0, [0] * height
        while True:
            size = widths[column]
            piece = min(size, 8)
            pixels = [row << piece | rows[y * columns + column] >> 8 - piece
                      for y, row in enumerate(pixels)]
            width += piece
            if size < 136:
                break
            column = count + size - 136
        glyphs.append((width, pixels))
    return height, first, ascent, glyphs


def ink_extent(width, rows):
    """The first inked column and the one after the last, or None for a blank glyph."""
    ink = 0
    for row in rows:
        ink |= row
    if not ink:
        return None
    return width - ink.bit_length(), width - (ink & -ink).bit_length() + 1


def common_width(glyphs):
    """The width that at least 3/4 of the glyphs with a width share, or None."""
    sizes = Counter(size for size, _ in glyphs if size)
    if not sizes:
        return None
    common, number = sizes.most_common(1)[0]
    return common if number * 4 >= sum(sizes.values()) * 3 else None


def common_shift(glyphs, extents, width):
    """The columns to move every glyph by, or None if the font isn't already fixed-width."""
    common = common_width(glyphs)
    if common is None:
        return None
    inked = [extent for (size, _), extent in zip(glyphs, extents) if size == common and extent]
    if common == width or not inked:
        return 0
    left = min(left for left, _ in inked)
    right = max(right for _, right in inked)
    return (width - (right - left)) // 2 - left


def encode(height, first, ascent, glyphs, share=False):
    """The .pf data for glyphs that are (width, rows as ints), or None if not in the font.

    With share, identical extra pieces are stored once.
    """
    count = len(glyphs)
    widths, columns, extra_widths, extra_columns = [], [], [], []
    shared = {}                     # (width byte, column) of an extra piece: its number
    for glyph in glyphs:
        if glyph is None:
            widths.append(0)
            columns.append(bytes(height))
            continue
        width, rows = glyph
        if width > 255:
            code = (first + len(widths)) & 255
            name = repr(chr(code)) if 32 <= code < 127 else f"${code:02X}"
            raise FontError(f"{name} is {width} pixels wide, at most 255")
        pieces = max(1, (width + 7) // 8)
        aligned = [row << pieces * 8 - width for row in rows]
        size = width - 8 * (pieces - 1)
        # last piece first, as each one's width byte names the piece after it
        for piece in range(pieces - 1, -1, -1):
            column = bytes(row >> 8 * (pieces - 1 - piece) & 255 for row in aligned)
            if not piece:
                widths.append(size)
                columns.append(column)
                break
            key = size, column
            number = shared.get(key) if share else None
            if number is None:
                number = shared[key] = len(extra_widths)
                extra_widths.append(size)
                extra_columns.append(column)
            size = 136 + number
    extra = len(extra_widths)
    most = min(113, 255 - count)
    if extra > most:
        raise FontError(f"too many wide glyphs: {extra} extra pieces, at most {most}")
    header = [height | (128 if extra else 0), first, count, ascent] + [extra] * bool(extra)
    lines = b"".join(bytes(line) for line in zip(*columns, *extra_columns))
    return bytes(header + widths + extra_widths) + lines


def make_fixed(data, width=8):
    """Return the .pf font `data` with every glyph that has a width made `width` pixels wide.

    A font that is fixed-width already (3/4 of its glyphs share a width) moves as a whole, so
    that its glyphs stay where they are relative to each other; otherwise each glyph is
    centered by its own ink.
    """
    height, first, ascent, glyphs = decode(data)
    extents = [ink_extent(size, rows) if size else None for size, rows in glyphs]
    too_wide = {(first + at) & 255: extent[1] - extent[0]
                for at, extent in enumerate(extents)
                if extent and extent[1] - extent[0] > width}
    if too_wide:
        names = " ".join(chr(code) if 32 < code < 127 else f"${code:02X}" for code in too_wide)
        raise FontError(f"wider than {width} pixels: {names} "
                        f"(the widest needs {max(too_wide.values())})")

    shift = common_shift(glyphs, extents, width)
    placed = []
    for (size, rows), extent in zip(glyphs, extents):
        if not size:
            placed.append(None)
        elif not extent:
            placed.append((width, [0] * height))
        else:
            left, right = extent
            ink_width = right - left
            if shift is None:
                at = (width - ink_width) // 2
            else:
                at = min(max(left + shift, 0), width - ink_width)
            placed.append((width, [row >> size - right << width - at - ink_width for row in rows]))
    return encode(height, first, ascent, placed)


def add_arguments(parser):
    """Add --fixed and --width to an argparse parser."""
    parser.add_argument("--fixed", action="store_true",
                        help="give all characters the same width, with their glyphs centered")
    parser.add_argument("--width", type=int, choices=range(1, 17), metavar="N",
                        help="with --fixed: that width in pixels, 1-16 (default 8)")


def check_arguments(parser, args):
    if args.width is not None and not args.fixed:
        parser.error("--width needs --fixed")
    if args.width is None:
        args.width = 8
