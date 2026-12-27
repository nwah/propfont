#!/usr/bin/env python3
"""Turn a .pf font (rows) into the Z80 library's order (columns): pfcol.py IN.pf OUT.pfc"""
import sys

def columns(pf):
    height, count = pf[0] & 127, pf[2]
    head, pieces = (5, count + pf[4]) if pf[0] & 128 else (4, count)
    data = pf[head + pieces:]
    return bytes(pf[:head + pieces]) + bytes(data[r * pieces + c] for c in range(pieces) for r in range(height))

if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(columns(open(sys.argv[1], 'rb').read()))
