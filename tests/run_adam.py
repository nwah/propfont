#!/usr/bin/env python3
"""As run_msx.py, with the Coleco Adam library: openMSX with an Adam's memory, VDP and
NMI (adam_machine.xml). Usage: run_adam.py [--styled] [--tables=K] [seed]"""
import os, re, shutil, subprocess
import run_msx as msx

DRIVER = msx.here + '/adam_driver.asm'

def assemble(d, data, styling=False):
    """Build app.bin in d; return the addresses of the public labels."""
    os.makedirs(d, exist_ok=True)
    for old in 'app.bin', 'app.map', 'vram.bin', 'fast.txt':
        if os.path.exists(f'{d}/{old}'): os.remove(f'{d}/{old}')
    open(d + '/cases.bin', 'wb').write(data)
    extra = ['-DSTYLED', msx.STYLE_LIB] if styling else []
    subprocess.run(['z88dk-z80asm', '-b', '-O.', '-m', '-r=0', '-D__ADAM__',
                    '-DPF_TABLES=' + msx.run.TABLES,
                    f'-I{msx.root}/src/z88dk', '-o=app.bin', DRIVER, msx.LIB, *extra],
                   cwd=d, check=True)
    if os.path.getsize(d + '/app.bin') > msx.BASE: raise RuntimeError('app.bin is too long')
    text = open(d + '/app.map').read()
    return {k: int(v, 16) for k, v in re.findall(r'^(\w+)\s*=\s*\$([0-9A-F]+)', text, re.M)}

msx.NAME, msx.BIOS_END, msx.assemble = 'adam', 0, assemble
msx.MACHINE = ['-machine', 'propfont-adam']
USER_DATA = msx.out + '/openmsx'  # openMSX looks for machines here
msx.ENV = dict(os.environ, OPENMSX_USER_DATA=USER_DATA)
msx.SETUP = f'''
after boot {{
  foreach {{name address}} {{app.bin 0 cases.bin {msx.BASE}}} {{
      set file [open $name rb]
      debug write_block memory $address [read $file]
      close $file
  }}
  reg PC 0
}}
'''

if __name__ == '__main__':
    os.makedirs(USER_DATA + '/machines', exist_ok=True)
    shutil.copy(msx.here + '/adam_machine.xml', USER_DATA + '/machines/propfont-adam.xml')
    msx.main()
