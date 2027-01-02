#!/bin/sh
# Make fonts/proportional, and Courier in fonts/mono, from the X Window System's font packages,
# unpacked:
#   x11fonts.sh font-adobe-75dpi-1.0.4 font-adobe-100dpi-1.0.4 font-bitstream-75dpi-1.0.4
# They are at https://www.x.org/archive/individual/font/
# The fonts are named by family, style and size in pixels, from the FONT line of the BDF.
# If two packages have the same one, the first is used. Those over 16 rows are left out.
set -e
test $# -gt 0 || { sed -n '2,4s/^# *//p' "$0"; exit 1; }
tools=$(dirname "$0")
fonts=$tools/../fonts/proportional
mono=$tools/../fonts/mono
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$fonts" "$mono"
# Fuji Sans, and the others in fonts/mono, are not from X11
find "$fonts" -maxdepth 1 -name '*.pf' ! -name 'FujiSans-*' -exec rm -f {} +
rm -f "$mono"/Courier-*.pf

for package; do
  license=$(basename "$package" | sed -E 's/^font-([a-z]+).*/\1/')
  cp "$package/COPYING" "$fonts/COPYING.$license"
  rm -f "$work"/*
  # it fails if any font is too big, which is expected, but nothing else is
  python3 "$tools/bdf2pf.py" -o "$work" "$package"/*.bdf > /dev/null 2> "$work/errors" || true
  if grep -v -e 'too tall' -e 'too many wide' "$work/errors" >&2; then exit 1; fi
  for font in "$work"/*.pf; do
    # -foundry-family-weight-slant-width-style-pixels-...
    name=$(awk -F- '$1 == "FONT " {
      gsub(/ /, "", $3)
      style = ($4 == "Bold" ? "Bold" : "") ($5 == "O" ? "Oblique" : $5 == "I" ? "Italic" : "")
      print $3 (style ? "-" style : "") "-" $8
      exit }' "$package/$(basename "$font" .pf).bdf")
    case $name in
      Terminal-*) continue;;            # not a text face, and half of it is in DEC's own encoding
      "") echo "$font: no FONT name" >&2; exit 1;;
    esac
    case $name in
      Courier-*) target=$mono; cp "$package/COPYING" "$mono/COPYING.$license";;
      *) target=$fonts;;
    esac
    test -e "$target/$name.pf" || mv "$font" "$target/$name.pf"
  done
done
ls "$fonts"/*.pf "$mono"/Courier-*.pf | grep -vc /FujiSans- | sed 's/ *//; s/$/ fonts/'
