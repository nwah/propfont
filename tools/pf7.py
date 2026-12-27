#!/usr/bin/env python3
"""Turn a .pf font (8 pixels to a byte, bit 7 leftmost) into the Apple II's order, 7 pixels to
a byte with bit 0 leftmost: pf7.py IN.pf OUT.pf7. See src/cc65/propfont.inc."""
import sys


def unpack(font):
    """Header fields, then the width and the rows of each glyph; a row is a list of pixels"""
    height, first, count, ascent = font[0] & 127, *font[1:4]
    head, columns = (5, count + font[4]) if font[0] & 128 else (4, count)
    widths, rows = font[head:head + columns], font[head + columns:]
    glyphs = []
    for glyph in range(count):
        pixels = [[] for _ in range(height)]
        column = glyph
        while True:
            width = widths[column]
            for row in range(height):
                byte = rows[row * columns + column]
                pixels[row] += [byte >> 7 - bit & 1 for bit in range(min(width, 8))]
            if width < 128:
                break
            column = count + width - 136
        glyphs.append(pixels)
    return height, first, ascent, glyphs


def pack(height, first, ascent, glyphs):
    """The font as bytes, 7 pixels to a piece"""
    widths, more_widths = [], []
    rows, more_rows = [[] for _ in range(height)], [[] for _ in range(height)]
    for pixels in glyphs:
        width = len(pixels[0])
        pieces = max(1, (width + 6) // 7)
        link = len(more_widths)
        sizes = [135 + link + piece for piece in range(pieces - 1)] + [width - 7 * (pieces - 1)]
        widths.append(sizes[0])
        more_widths += sizes[1:]
        for row in range(height):
            data = [sum(pixel << bit for bit, pixel in enumerate(pixels[row][at:at + 7]))
                    for at in range(0, 7 * pieces, 7)]
            rows[row].append(data[0])
            more_rows[row] += data[1:]
    extra = len(more_widths)
    if extra > 113 or len(glyphs) + extra > 255:
        raise SystemExit('too many wide glyphs')
    head = [height | (128 if extra else 0), first, len(glyphs), ascent] + [extra] * bool(extra)
    return bytes(head + widths + more_widths + sum((own + more for own, more in
                                                    zip(rows, more_rows)), []))


if __name__ == '__main__':
    with open(sys.argv[1], 'rb') as source:
        font = unpack(source.read())
    with open(sys.argv[2], 'wb') as target:
        target.write(pack(*font))
