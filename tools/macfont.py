#!/usr/bin/env python3
"""Extract bitmap fonts (NFNT/FONT resources) from classic Mac OS font files.

For every strike found this writes NAME.bin (glyph pixels), NAME.json (metrics)
and NAME.png (contact sheet), plus with --propfont NAME.pf, a font for the Atari
renderer in src/cc65/propfont.inc (with --fixed, all its characters have the same width).
All integers in the Mac formats are big-endian.
"""
import argparse
import json
import os
import re
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

from pffixed import FontError, add_arguments, check_arguments, make_fixed

STYLES = ("Bold", "Italic", "Underline", "Outline", "Shadow", "Condensed", "Extended")
FONT_TYPES = (b"FOND", b"NFNT", b"FONT")
MAX_METRIC = 1024              # far beyond any real font; stops absurd work
MAX_SHEET_PIXELS = 40_000_000

# The Atari's international character set: codes 0-26, 96 and 123; the rest is ASCII.
# Code 0 would end a string, so a font has it as 128 (0 in inverse video).
INTERNATIONAL = {code or 128: char for code, char in enumerate("áùÑÉçôòì£ïüäÖúóöÜâûîéèñêåàÅ")}
INTERNATIONAL.update({96: "¡", 123: "Ä"})

# The MSX's character sets from code 128, each with the characters that Mac fonts can have,
# spelled as Python decodes them: ∆ and ∑ are the MSX's Greek letters, ◊ its diamond.
# The rest (graphics, some symbols and Greek letters) is blank here. 32-126 is ASCII.
_SYMBOLS = " ß π∑ µ   Ω ∞   " " ±≥≤  ÷≈° ·√    "
_LATIN = ("É" "æÆôöòûùÿÖÜ¢£¥ ƒáíóúñÑªº¿ ¬  ¡«»"
          "Ãã  Õõ      ◊‰¶§" + " " * 24 + "∆‡      " + _SYMBOLS)
_CYRILLIC = "юабцдефгхийклмнопярстужвьызшэщчъ"
MSX_CHARSETS = {name: {code: char for code, char in enumerate(chars, 128) if char != " "}
                for name, chars in {
    "international": "ÇüéâäàåçêëèïîìÄÅ" + _LATIN,
    "brazilian": "ÇüéâÁà¨çêÍÓÚÂÊÔÀ" + _LATIN,
    # no capital hard sign: 255 is the cursor. The Mac's € is ¤ in the old Cyrillic fonts
    "russian": (" " * 24 + "∆‡      " + _SYMBOLS)[:63] + "€" + _CYRILLIC + _CYRILLIC.upper()[:-1],
}.items()}
# When a font's wide glyphs don't leave room for a whole set, only these codes: up to ß, or
# from the first Cyrillic letter on past 255 to 0-126. That loses a few symbols.
MSX_LETTERS = {"international": range(32, 226), "brazilian": range(32, 226),
               "russian": range(192, 256 + 127)}


def take(data, offset, length):
    """Bounds-checked slice."""
    if offset < 0 or length < 0 or offset + length > len(data):
        raise FontError("truncated or damaged data")
    return data[offset:offset + length]


def unpack(fmt, data, offset=0):
    return struct.unpack(fmt, take(data, offset, struct.calcsize(fmt)))


def pascal_string(data, offset):
    length = unpack(">B", data, offset)[0]
    return take(data, offset + 1, length).decode("mac_roman")


# ---- finding and reading the resource fork ----------------------------------

def parse_map(fork):
    """Parse a resource fork into {type: {id: (name, attributes, data_offset)}}."""
    data_off, map_off, data_len, map_len = unpack(">IIII", fork)
    if map_len < 30:
        raise FontError("not a resource fork")
    take(fork, data_off, data_len)
    rmap = take(fork, map_off, map_len)
    type_list, name_list = unpack(">HH", rmap, 24)
    type_count = (unpack(">H", rmap, type_list)[0] + 1) & 0xFFFF
    resources, total = {}, 0
    for t in range(type_count):
        rtype, count, ref_list = unpack(">4sHH", rmap, type_list + 2 + 8 * t)
        total += count + 1
        if total > map_len // 12:      # reference entries are 12 bytes each
            raise FontError("damaged resource map")
        entries = resources.setdefault(rtype, {})
        for r in range(count + 1):
            res_id, name_off, packed = unpack(">hHI", rmap, type_list + ref_list + 12 * r)
            name = "" if name_off == 0xFFFF else pascal_string(rmap, name_list + name_off)
            # top byte of `packed` is the attributes, the rest the data offset
            entries.setdefault(res_id, (name, packed >> 24, data_off + (packed & 0xFFFFFF)))
    return resources


def resource_data(fork, resource):
    offset = resource[2]
    return take(fork, offset + 4, unpack(">I", fork, offset)[0])


def apple_fork(data):
    """Resource fork (entry id 2) of an AppleSingle or AppleDouble file."""
    if data[:4] not in (b"\x00\x05\x16\x00", b"\x00\x05\x16\x07"):
        return
    for i in range(unpack(">H", data, 24)[0]):
        entry_id, offset, length = unpack(">III", data, 26 + 12 * i)
        if entry_id == 2:
            yield take(data, offset, length)


def macbinary_forks(data):
    """128-byte header, optional secondary header, data fork, resource fork."""
    if len(data) < 128 or data[0] or not 1 <= data[1] <= 63 or data[74]:
        return
    data_len, rsrc_len = unpack(">II", data, 83)
    secondary = (unpack(">H", data, 120)[0] + 127) // 128 * 128
    # MacBinary I has no secondary header, so also try without one
    for extra in dict.fromkeys((secondary, 0)):
        start = 128 + extra + (data_len + 127) // 128 * 128
        if start + rsrc_len <= len(data):
            yield data[start:start + rsrc_len]


def read_optional(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return b""


def candidate_forks(path, data):
    """Everything that might be the resource fork, most likely first."""
    folder, base = os.path.split(path)
    yield lambda: [read_optional(path + "/..namedfork/rsrc")]
    yield lambda: apple_fork(data)
    for sibling in ("._" + base, os.path.join("__MACOSX", "._" + base)):
        yield lambda: apple_fork(read_optional(os.path.join(folder, sibling)))
    yield lambda: [data]
    yield lambda: macbinary_forks(data)


def load_resources(path):
    with open(path, "rb") as f:
        data = f.read()
    for candidates in candidate_forks(path, data):
        try:
            for fork in candidates():
                if fork:
                    try:
                        return fork, parse_map(fork)
                    except FontError:
                        pass
        except FontError:
            pass
    if data.startswith((b"(This file must be converted with BinHex", b"SIT!", b"StuffIt")):
        raise FontError("BinHex/StuffIt archive: unpack it first")
    raise FontError("no readable resource fork (not a Mac font file, or damaged)")


# ---- naming the strikes -----------------------------------------------------

def find_strikes(fork, resources, warn):
    """List (type, id, family, size, style_bits, encoding); size None means "from header"."""
    usable = {}
    for rtype in FONT_TYPES:
        usable[rtype] = {}
        for res_id, res in resources.get(rtype, {}).items():
            # some fonts set the flag on plain data, so look for the signature too
            if res[1] & 1 and fork[res[2] + 4:res[2] + 8] == b"\xa8\x9f\x65\x72":
                warn(f"skipping compressed {rtype.decode()} {res_id}")
            else:
                usable[rtype][res_id] = res

    strikes, families = {}, {}
    for fond_id, fond in usable[b"FOND"].items():
        try:
            data = resource_data(fork, fond)
            fam_id = unpack(">h", data, 2)[0]
            families.setdefault(fam_id, fond[0])
            count = (unpack(">H", data, 52)[0] + 1) & 0xFFFF   # association table
            for i in range(count):
                size, style, res_id = unpack(">HHh", data, 54 + 6 * i)
                rtype = b"NFNT" if res_id in usable[b"NFNT"] else b"FONT"
                if size and res_id in usable[rtype]:           # size 0 = outline
                    family = fond[0] or f"Font{fam_id}"
                    # ids from 16384 are in blocks of 512 for each script; the 7th is Cyrillic
                    encoding = "mac_cyrillic" if 19456 <= fam_id < 19968 else "mac_roman"
                    strikes.setdefault((rtype, res_id), (family, size, style, encoding))
        except FontError as e:
            warn(f"FOND {fond_id}: {e}", failed=True)

    # old-style FONT resources encode family and size in the id
    for res_id in usable[b"FONT"]:
        family_id, size = divmod(res_id & 0xFFFF, 128)
        if size and (b"FONT", res_id) not in strikes:
            carrier = (family_id * 128 + 0x8000) % 0x10000 - 0x8000   # back to signed
            name = resources[b"FONT"].get(carrier, ("",))[0]
            name = name or families.get(family_id) or f"Font{family_id}"
            strikes[b"FONT", res_id] = (name, size, 0, "mac_roman")

    for res_id, res in usable[b"NFNT"].items():
        strikes.setdefault((b"NFNT", res_id), (res[0] or f"NFNT{res_id}", None, 0, "mac_roman"))
    return [key + value for key, value in strikes.items()]


# ---- decoding a strike ------------------------------------------------------

def decode_strike(data, encoding="mac_roman"):
    """Return (metrics, glyphs, missing_glyph), or None if it isn't 1 bit deep."""
    (font_type, first, last, wid_max, kern_max, n_descent, _rect_width, height,
     owt_loc, ascent, descent, leading, row_words) = unpack(">4H2h3H3hH", data)
    if font_type & 0x0C:                # bits 2-3: log2 of the depth
        return None
    if not (first <= last <= 255 and 0 < height <= MAX_METRIC
            and abs(kern_max) <= MAX_METRIC):
        raise FontError("implausible font header")

    row_len = row_words * 2
    bitmap = take(data, 26, row_len * height)
    count = last - first + 3            # characters, missing glyph, terminator
    loc = unpack(f">{count}H", data, 26 + len(bitmap))
    if list(loc) != sorted(loc) or loc[-1] > row_len * 8:
        raise FontError("bad glyph location table")
    # the offset/width table is owTLoc words past the owTLoc field (byte 16);
    # a positive nDescent supplies the high 16 bits of that distance
    if n_descent > 0:
        owt_loc |= n_descent << 16
    # its last entry is unused, and the earliest Apple fonts leave it out
    widths = unpack(f">{count - 1}H", data, 16 + 2 * owt_loc)

    rows = [int.from_bytes(bitmap[y * row_len:(y + 1) * row_len], "big")
            for y in range(height)]
    glyphs, missing = [], None
    for i in range(count - 1):
        if widths[i] == 0xFFFF:         # character not in the font
            continue
        offset, advance = divmod(widths[i], 256)
        width = loc[i + 1] - loc[i]
        row_bytes = (width + 7) // 8
        # cut the glyph's columns out of each row and left-align them in bytes
        pixels = b"".join(
            (((row >> (row_len * 8 - loc[i + 1])) & ((1 << width) - 1))
             << (row_bytes * 8 - width)).to_bytes(row_bytes, "big")
            for row in rows)
        code = first + i if first + i <= last else None
        char = None
        if code is not None and code >= 32 and code != 127:
            char = bytes([code]).decode(encoding, "replace")
        glyph = {"code": code, "char": char, "width": width, "row_bytes": row_bytes,
                 "x": kern_max + offset, "advance": advance, "pixels": pixels}
        if code is None:
            missing = glyph
        else:
            glyphs.append(glyph)

    metrics = {"height": height, "ascent": ascent, "descent": descent,
               "leading": leading, "max_width": wid_max, "kern_max": kern_max,
               "first_char": first, "last_char": last,
               "fixed_width": len({g["advance"] for g in glyphs}) <= 1}
    return metrics, glyphs, missing


# ---- output -----------------------------------------------------------------

def contact_sheet(name, metrics, glyphs, missing, scale):
    height, ascent = metrics["height"], metrics["ascent"]
    every = glyphs + ([missing] if missing else [])
    # horizontal extent of the largest glyph, relative to the pen position
    left = min([0] + [g["x"] for g in every])
    right = max([1] + [max(g["advance"], g["x"] + g["width"]) for g in every])

    font = ImageFont.load_default(size=11)
    by_code = {g["code"]: g for g in glyphs}
    rows = range(metrics["first_char"] // 16, metrics["last_char"] // 16 + 1)

    def label_for(code):
        if code is None:
            return "missing"
        return f"{code:02X} {chr(code)}" if 32 < code < 127 else f"{code:02X}"

    codes = [row * 16 + column for row in rows for column in range(16)]
    pad, label_h = 4, 15
    label_w = max(int(font.getlength(label_for(c))) + 1 for c in codes + [None])
    cell_w = max((right - left) * scale, label_w) + 2 * pad
    cell_h = label_h + height * scale + 2 * pad
    title = (f"{name}   height {height}, ascent {ascent}, descent {metrics['descent']},"
             f" {len(glyphs)} glyphs")
    top = 24
    sheet_w = max(16 * cell_w + 1, int(font.getlength(title)) + 2 * pad)
    sheet_h = top + (len(rows) + bool(missing)) * cell_h + 1
    if sheet_w * sheet_h > MAX_SHEET_PIXELS:
        raise FontError("contact sheet would be too large (try a smaller --scale)")

    sheet = Image.new("RGB", (sheet_w, sheet_h), "white")
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 5), title, fill="black", font=font)

    def cell(column, row, label, glyph):
        x, y = column * cell_w, top + row * cell_h
        draw.rectangle((x, y, x + cell_w, y + cell_h),
                       fill="white" if glyph else (224, 224, 224), outline=(190, 190, 190))
        draw.text((x + pad, y + 2), label, fill=(110, 110, 110), font=font)
        if not glyph:
            return
        pen = x + pad - left * scale
        glyph_top = y + pad + label_h
        if glyph["advance"]:
            draw.rectangle((pen, glyph_top, pen + glyph["advance"] * scale - 1,
                            glyph_top + height * scale - 1), fill=(220, 235, 255))
        if 0 <= ascent <= height:
            baseline = glyph_top + ascent * scale
            draw.line((x + 1, baseline, x + cell_w - 1, baseline), fill=(240, 160, 160))
        if glyph["width"]:          # ink goes last, on top of the guides
            mask = Image.frombytes("1", (glyph["width"], height), glyph["pixels"])
            mask = mask.resize((glyph["width"] * scale, height * scale), Image.NEAREST)
            sheet.paste((0, 0, 0), (pen + glyph["x"] * scale, glyph_top), mask)

    for i, code in enumerate(codes):
        cell(i % 16, i // 16, label_for(code), by_code.get(code))
    if missing:
        cell(0, len(rows), label_for(None), missing)
    return sheet


def write_strike(outdir, name, info, metrics, glyphs, missing, sheet):
    blob = bytearray()
    records = []
    for g in glyphs + ([missing] if missing else []):
        record = {"code": g["code"], "char": g["char"], "offset": len(blob)}
        record.update((k, g[k]) for k in ("width", "row_bytes", "x", "advance"))
        records.append(json.dumps(record, ensure_ascii=False))
        blob += g["pixels"]
    missing_record = records.pop() if missing else "null"

    head = {"format": 1, **info, "bitmap": name + ".bin", "bitmap_bytes": len(blob), **metrics}
    lines = [f'  "{k}": {json.dumps(v, ensure_ascii=False)},' for k, v in head.items()]
    glyph_lines = ",\n".join("    " + r for r in records)
    text = "\n".join(["{", *lines, '  "glyphs": [', glyph_lines, "  ],",
                      f'  "missing_glyph": {missing_record}', "}", ""])

    path = os.path.join(outdir, name)
    with open(path + ".bin", "wb") as f:
        f.write(blob)
    with open(path + ".json", "w", encoding="utf-8", errors="replace") as f:
        f.write(text)
    sheet.save(path + ".png")


def make_propfont(metrics, glyphs, gap=0, charset=None, codes=None):
    """Convert to .pf and return the data.  Printable ASCII only, or with
    charset, a {code: character}, also those, in place of the ASCII at their codes.
    codes: the range of codes to include, which can go on past 255 to 0; default all.

    .pf: height, first char, count, ascent; count widths (0-8); then each row
    from the top as one byte per glyph, bit 7 leftmost.

    If any glyph is wider than 8 pixels: height | 0x80, first char, count (of
    characters), ascent, extra (1-113 extra pieces); then count + extra widths
    and rows of count + extra bytes.  Glyphs are cut into pieces of 8 pixels:
    the first is the character's own column, the rest are among the extra ones
    after the characters.  A width of 0-8 is a final piece; 136 + k is 8 pixels
    that continue to the right in column count + k.

    gap: blank columns wanted right of each glyph's ink, except the underscore.
    They come from the blank columns on its left if it has any, else it gets wider.
    """
    by_code = {g["code"]: g for g in glyphs if 32 <= g["code"] <= 126}
    if not by_code:
        raise FontError("no printable ASCII characters")
    if charset:
        by_char = {g["char"]: g for g in glyphs}
        by_code.update((code, by_char.get(char)) for code, char in charset.items())
    present = [code for code, g in by_code.items() if g]      # the others get width 0
    codes = codes or range(min(present), max(present) + 1)
    height, widths, columns = metrics["height"], [], []
    extra_widths, extra_columns = [], []      # second and later pieces
    for code in codes:
        g = by_code.get(code & 255)
        if not g:
            widths.append(0)
            columns.append(bytes(height))
            continue
        # no kerning: the cell covers both the advance and any overhanging ink
        left, right = 0, g["advance"]
        if g["width"]:
            left, right = min(left, g["x"]), max(right, g["x"] + g["width"])
        cell, size = right - left, g["row_bytes"]
        rows = [0] * height
        if g["width"]:
            rows = [int.from_bytes(g["pixels"][y * size:(y + 1) * size], "big")
                    >> (size * 8 - g["width"]) << (right - g["x"] - g["width"])
                    for y in range(height)]
        ink = 0
        for row in rows:
            ink |= row
        if ink and g["char"] != "_":
            need = max(gap - ((ink & -ink).bit_length() - 1), 0)
            cell += max(need - (cell - ink.bit_length()), 0)
            rows = [row << need for row in rows]
        if cell > 255:
            raise FontError(f"{g['char']!r} is {cell} pixels wide, at most 255")
        count = max(1, (cell + 7) // 8)       # pieces
        data = [(row << (count * 8 - cell)).to_bytes(count, "big") for row in rows]
        link = len(extra_widths)
        first, *others = ([136 + link + i for i in range(count - 1)]
                          + [cell - 8 * (count - 1)])
        widths.append(first)
        columns.append(bytes(row[0] for row in data))
        extra_widths += others
        extra_columns += [bytes(row[i] for row in data) for i in range(1, count)]

    extra = len(extra_widths)
    most = min(113, 255 - len(codes))
    if extra > most:
        raise FontError(f"too many wide glyphs: {extra} extra pieces, at most {most}")
    widths += extra_widths
    columns += extra_columns

    # too tall: drop rows that are blank in every glyph, top first
    lines = [bytes(line) for line in zip(*columns)]
    used = [y for y, line in enumerate(lines) if any(line)]
    excess = max(height - 16, 0)
    top = min(excess, used[0] if used else height)
    bottom = min(excess - top, height - 1 - used[-1] if used else 0)
    lines = lines[top:height - bottom]
    if len(lines) > 16:
        raise FontError(f"too tall: {len(lines)} rows of ink, at most 16")
    ascent = min(max(metrics["ascent"] - top, 0), len(lines))
    header = bytes((len(lines), codes.start, len(codes), ascent))
    if extra:
        header = bytes((len(lines) | 0x80,)) + header[1:] + bytes((extra,))
    return header + bytes(widths) + b"".join(lines)


def unique_name(family, size, style, res_id, used):
    base = "-".join([family, str(size), *style])
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base)[:200]
    name, counter = base, 1
    while name.lower() in used:       # macOS filesystems ignore case
        name = f"{base}-{res_id}" + (f"-{counter}" if counter > 1 else "")
        counter += 1
    used.add(name.lower())
    return name


def process_file(path, args, used):
    """Extract every strike in one file; return False if anything went wrong."""
    ok = True

    def warn(message, failed=False):
        nonlocal ok
        ok = ok and not failed
        print(f"{path}: {message}", file=sys.stderr)

    try:
        fork, resources = load_resources(path)
        strikes = find_strikes(fork, resources, warn)
    except (FontError, OSError) as e:
        warn(str(e), failed=True)
        return False

    found = 0
    for rtype, res_id, family, size, style_bits, encoding in strikes:
        label = f"{rtype.decode()} {res_id}"
        try:
            decoded = decode_strike(resource_data(fork, resources[rtype][res_id]), encoding)
            if decoded is None:
                warn(f"{label}: skipping, more than 1 bit per pixel")
                continue
            metrics, glyphs, missing = decoded
            if size is None:
                size = metrics["ascent"] + metrics["descent"]
            style = [s for bit, s in enumerate(STYLES) if style_bits >> bit & 1]
            name = unique_name(family, size, style, res_id, used)
            if not args.list:
                sheet = contact_sheet(name, metrics, glyphs, missing, args.scale)
                info = {"family": family, "size": size, "style": style,
                        "source": os.path.basename(path),
                        "resource": {"type": rtype.decode(), "id": res_id}}
                os.makedirs(args.outdir, exist_ok=True)
                write_strike(args.outdir, name, info, metrics, glyphs, missing, sheet)
            if args.propfont and not args.list:
                try:
                    if args.msx and ("я" if args.msx == "russian" else "é") not in (
                            g["char"] for g in glyphs):
                        raise FontError(f"no {args.msx} characters in this font")
                    charset = INTERNATIONAL if args.international else MSX_CHARSETS.get(args.msx)
                    try:
                        data = make_propfont(metrics, glyphs, args.gap, charset)
                    except FontError:
                        if not args.msx:
                            raise
                        data = make_propfont(metrics, glyphs, args.gap, charset,
                                             MSX_LETTERS[args.msx])
                        warn(f"{label}: propfont: many wide glyphs, so some symbols are left out")
                    if args.fixed:
                        data = make_fixed(data, args.width)
                    with open(os.path.join(args.outdir, name + ".pf"), "wb") as f:
                        f.write(data)
                except FontError as e:
                    warn(f"{label}: propfont: {e}", failed=True)
            print(f"{name}: {label}, {len(glyphs)} glyphs, height {metrics['height']}")
            found += 1
        except (FontError, OSError) as e:
            warn(f"{label}: {e}", failed=True)

    if not found and ok:
        only_truetype = b"sfnt" in resources and not strikes
        warn("no bitmap fonts" + (" (only TrueType 'sfnt')" if only_truetype else ""),
             failed=True)
    return ok


def main():
    def positive(text):
        value = int(text)
        if value < 1:
            raise argparse.ArgumentTypeError("must be at least 1")
        return value

    parser = argparse.ArgumentParser(
        description="Extract bitmap fonts from classic Mac OS font files.")
    parser.add_argument("-o", dest="outdir", default=".", help="output directory")
    parser.add_argument("-l", dest="list", action="store_true",
                        help="list the bitmap fonts, write nothing")
    parser.add_argument("--scale", type=positive, default=3,
                        help="contact sheet pixel zoom (default 3)")
    parser.add_argument("--propfont", action="store_true",
                        help="also write NAME.pf for src/cc65/propfont.inc")
    parser.add_argument("--gap", type=int, choices=range(5), default=0,
                        help="with --propfont: at least this many blank columns "
                             "right of each glyph (default 0: the font's own spacing)")
    add_arguments(parser)
    charsets = parser.add_mutually_exclusive_group()
    charsets.add_argument("--international", action="store_true",
                          help="with --propfont: the Atari's international character "
                               "set instead of ASCII")
    charsets.add_argument("--msx", choices=MSX_CHARSETS, metavar="SET",
                          help="with --propfont: an MSX character set instead of ASCII: "
                               "international, brazilian or russian (from a Cyrillic font)")
    parser.add_argument("files", nargs="+", metavar="FILE")
    args = parser.parse_intermixed_args()   # allow options among the files
    check_arguments(parser, args)
    if args.fixed and not args.propfont:
        parser.error("--fixed needs --propfont")

    used = set()
    results = [process_file(path, args, used) for path in args.files]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
