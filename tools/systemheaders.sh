#!/bin/sh
# Make the C headers pf_system_*.h in src/cc65, src/z88dk and src/cmoc from fonts/system, with the machines'
# own characters in the format each library takes. No arguments. pf_system.h, which is written by hand,
# includes the right one:
#   pf_system_NAME.h      the fixed font, which pf_system_init makes the others from. The Atari, C64, MSX
#                         and ZX Spectrum have none, as the program reads the ROM there
#   pf_system_NAME_rom.h  all three, finished: PF_SYSTEM_ROM says which one the program gets
set -e
root=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# array TYPE FILE: the file as a C array
array() {
  printf 'static %s pf_system_font[%d] = {\n' "$1" "$(wc -c < "$2")"
  od -An -v -tu1 "$2" | sed -E 's/^ +//; s/ +$//; s/ +/,/g; s/$/,/' | sed '$s/,$//'
  echo '};'
}

# save FILE: what comes in, as the header
save() {
  { echo "/* Made by tools/systemheaders.sh from fonts/system. Don't include it: use pf_system.h. */"; cat; } > "$work/header"
  mv "$work/header" "$root/$1"
  echo "$1"
}

# header DIRECTORY NAME FONT ROWS CONVERTER [rom]: the converter is a tool, or cp; rom if it can be read
header() {
  cp "$root/fonts/system/$3-Fixed-$4.pf" "$work/FIXED.pf"
  cp "$root/fonts/system/$3-$4.pf" "$work/PROPORTIONAL.pf"
  python3 "$root/tools/pfsans.py" "$work/PROPORTIONAL.pf" "$work/SANS.pf"
  for style in FIXED PROPORTIONAL SANS; do
    case $5 in
      cp) cp "$work/$style.pf" "$work/$style";;
      *) python3 "$root/tools/$5" "$work/$style.pf" "$work/$style";;
    esac
  done
  for style in FIXED PROPORTIONAL SANS; do
    echo "#if PF_SYSTEM_ROM == PF_SYSTEM_$style"
    array 'const unsigned char' "$work/$style"
    echo '#endif'
  done | save "src/$1/pf_system_$2_rom.h"
  if [ "$6" != rom ]; then
    array 'unsigned char' "$work/FIXED" | save "src/$1/pf_system_$2.h"
  fi
}

header cc65 atari Atari 8 cp rom
header cc65 apple2 AppleII 8 pf7.py
header cc65 apple2e AppleIIe 8 pf7.py
header cc65 c64 C64 8 pfpet.py rom
header z88dk msx MSX 8 pfcol.py rom
header z88dk zx ZXSpectrum 8 pfcol.py rom
header z88dk adam Adam 8 pfcol.py
header cmoc coco CoCo 8 pfcol.py
header cmoc coco2b CoCo2B 9 pfcol.py
header cmoc coco3 CoCo3 8 pfcol.py
