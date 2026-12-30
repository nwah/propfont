#!/usr/bin/env python3
"""Turn a z88dk library into one that stock SDCC links: sdcclib.py IN.lib OUT.lib WORKDIR

z88dk-z80nm lists each object's bytes, symbols and unresolved expressions. Each object is written
again as WORKDIR/<module>.s for sdasz80, assembled, and archived with sdar."""
import ast, os, re, subprocess, sys

# The sections, and the label each is referred to by, so that local names cannot clash
BASES = {'': 'code', 'bss_user': 'data'}
# PF_WORK is page aligned, which sdld cannot do. propfont_work has room for this to round up.
WORK_MODULE, WORK_EXPRESSION = 'propfont_work', '(buffer+255)/256*256'

# A value is (symbol, pages, number): symbol + pages*P + number, where PF_WORK is 256*P and P is
# the page number that only the linker knows. The symbol is None, ('own', section) or ('extern', name).
WORK = (None, 256, 0)

class Module:
    def __init__(self):
        self.name, self.sizes, self.data = '', {}, {}
        self.symbols = {}  # name -> (scope, type, value, section)
        self.externs, self.computed = set(), {}
        self.patches = []  # (type, offset, expression) in section ""

def fail(module, message):
    sys.exit('sdcclib: %s: %s' % (module, message))

def parse(text):
    modules = {}
    for block in re.split(r'^Object +file .*\n', text, flags=re.M)[1:]:
        m, part, section = Module(), None, None
        for line in block.splitlines():
            if not line.strip():
                continue
            if head := re.match(r'  (\w+)(?: "?([^":]*)"?)?:\s*(.*)', line):
                part = head[1]
                if part == 'Name':
                    m.name = head[3]
                elif part == 'Section':
                    section, m.sizes[head[2]] = head[2], int(head[3].split()[0])
                    m.data[section] = bytearray()
                    if section not in BASES:
                        fail(m.name, 'unsupported section ' + section)
                elif part not in ('CPU', 'Symbols', 'Externs', 'Expressions', 'Strings'):
                    fail(m.name, 'unsupported part: ' + line.strip())
            elif part == 'Section' and (bytes_ := re.match(r'    C \$\w+: (.*)', line)):
                m.data[section] += bytes.fromhex(bytes_[1])
            elif part == 'Symbols' and (s := re.match(
                    r'    ([LG]) ([CA=]) \$(\w+): (\S+) \(section "?([^")]*)', line)):
                scope, kind, value, name, where = s.groups()
                value = int(value, 16)
                if kind == 'C':
                    if scope == 'G':
                        fail(m.name, 'unsupported global constant ' + name)
                    value -= (value & 0x80000000) * 2
                m.symbols[name] = (scope, kind, value, where)
            elif part == 'Externs' and (x := re.match(r'    U +(\S+)$', line)):
                m.externs.add(x[1])
            elif part == 'Expressions':
                e = re.match(r'    E (\S+) +\$\w+ \$(\w+) \d+: (.*) \(section "?([^")]*)"?\)', line)
                if not e:
                    fail(m.name, 'unsupported expression: ' + line.strip())
                kind, patch, expression, where = e.groups()
                if kind == '=':
                    name, expression = expression.split(' := ')
                    m.computed[name] = expression
                elif kind in ('U8', 'U16') and where == '':
                    m.patches.append((kind, int(patch, 16), expression))
                else:
                    fail(m.name, 'unsupported expression type %s: %s' % (kind, expression))
            elif part != 'Strings':
                fail(m.name, 'cannot parse: ' + line.strip())
        for section, data in m.data.items():
            if len(data) != m.sizes[section]:
                fail(m.name, 'section "%s" has %d of %d bytes' % (section, len(data), m.sizes[section]))
        modules[m.name] = m
    return modules

def lookup(m, name, seen=()):
    if name == 'PF_WORK':
        return WORK
    if name in m.symbols:
        scope, kind, value, section = m.symbols[name]
        if kind == 'C':
            return (None, 0, value)
        if kind == 'A':
            return (('own', section), 0, value)
        if name in seen or name not in m.computed:
            fail(m.name, 'cannot evaluate ' + name)
        return evaluate(m, m.computed[name], seen + (name,))
    if name in m.externs:
        return (('extern', name), 0, 0)
    fail(m.name, 'unknown symbol ' + name)

def evaluate(m, expression, seen=()):
    def bad():
        fail(m.name, 'unsupported expression: ' + expression)

    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return (None, 0, node.value)
        if isinstance(node, ast.Name):
            return lookup(m, node.id[2:], seen)
        if not isinstance(node, ast.BinOp):
            bad()
        (s, p, n), (t, q, k) = walk(node.left), walk(node.right)
        plain_left, plain_right = s is None and p == 0, t is None and q == 0
        if isinstance(node.op, ast.Add) and (s is None or t is None):
            value = (s or t, p + q, n + k)
        elif isinstance(node.op, ast.Sub) and t is None:
            value = (s, p - q, n - k)
        elif isinstance(node.op, ast.Mult) and plain_right and (s is None):
            value = (None, p * k, n * k)
        elif isinstance(node.op, ast.Mult) and plain_left and (t is None):
            value = (None, q * n, k * n)
        elif isinstance(node.op, ast.Div) and s is None and plain_right and k and p % k == 0 and n % k == 0:
            value = (None, p // k, n // k)
        else:
            bad()
        if value[1] not in (0, 1, 256):
            bad()
        return value

    # Python's syntax and precedence serve, with names marked so that none is a keyword
    try:
        tree = ast.parse(re.sub(r'\b([A-Za-z_]\w*)', r'v_\1', expression), mode='eval')
    except SyntaxError:
        bad()
    return walk(tree.body)

def aliases(modules):
    """sdasz80 cannot export another name for an external symbol, so every global computed symbol
    is made a label where its target is defined. Returns module -> [(name, section, offset)]."""
    owners = {}
    for m in modules.values():
        for name, (scope, kind, _, _) in m.symbols.items():
            if scope == 'G' and name != 'PF_WORK':
                if name in owners:
                    fail(m.name, '%s is also defined in %s' % (name, owners[name].name))
                owners[name] = m
    for m in modules.values():
        for name in m.externs - set(owners) - {'PF_WORK'}:
            fail(m.name, 'undefined symbol ' + name)

    def resolve(name, seen):
        m = owners[name]
        if name in seen:
            fail(m.name, 'circular definition of ' + name)
        symbol, pages, number = lookup(m, name)
        if symbol is None or pages:
            fail(m.name, '%s := %s is not an address' % (name, m.computed.get(name)))
        if symbol[0] == 'own':
            return m.name, symbol[1], number
        module, section, offset = resolve(symbol[1], seen + (name,))
        return module, section, offset + number

    labels = {name: [] for name in modules}
    for name, m in sorted(owners.items()):
        if m.symbols[name][1] == '=':
            module, section, offset = resolve(name, ())
            if not 0 <= offset <= modules[module].sizes.get(section, -1):
                fail(m.name, name + ' is outside its section')
            labels[module].append((name, section, offset))
        else:
            labels[m.name].append((name, m.symbols[name][3], m.symbols[name][2]))
    return labels

def source(m, labels):
    externs = set()

    def address(symbol, number):
        if symbol[0] == 'own':
            base = BASES[symbol[1]]
        else:
            base = symbol[1]
            externs.add(base)
        return base if not number else '%s %s 0x%X' % (base, '-' if number < 0 else '+', abs(number))

    def page(number):
        # The high byte of PF_WORK + number, for a number that is a whole number of pages
        if m.name != WORK_MODULE:
            externs.add('_pf_work')
        return '>(_pf_work + 255 + 0x%04X)' % number

    def patch(kind, expression):
        symbol, pages, number = evaluate(m, expression)
        if kind == 'U16':
            if symbol and not pages:
                return '.dw ' + address(symbol, number)
            if not symbol and not pages and -0x8000 <= number <= 0xFFFF:
                return '.dw 0x%04X' % (number & 0xFFFF)
            if not symbol and pages == 256 and 0 <= number <= 0xFFFF:
                return '.db 0x%02X, %s' % (number & 0xFF, page(number & 0xFF00))
        elif not symbol and not pages and -0x80 <= number <= 0xFF:
            return '.db 0x%02X' % (number & 0xFF)
        elif not symbol and pages == 1 and 0 <= number <= 0xFF:
            return '.db ' + page(number * 256)
        fail(m.name, 'unsupported %s expression: %s' % (kind, expression))

    def labelled(section, label):
        # Lines that reserve the section's size, with its labels in place
        size, lines, at = m.sizes.get(section, 0), [label + ':'], 0
        for offset, name in sorted((offset, name) for name, where, offset in labels if where == section):
            if offset > at:
                lines.append('\t.ds %d' % (offset - at))
                at = offset
            lines.append(name + '::')
        if size > at:
            lines.append('\t.ds %d' % (size - at))
        return lines

    # The code modifies itself, so it runs from RAM: SDCC's startup copies _INITIALIZER, which
    # has the bytes, to _INITIALIZED, which has the labels that the bytes are relocated to.
    code, lines, at = m.data.get('', b''), [], 0
    for kind, offset, expression in sorted(m.patches, key=lambda p: p[1]) + [(None, len(code), '')]:
        if not at <= offset <= len(code):
            fail(m.name, 'bad patch offset for ' + expression)
        lines += ['\t.db ' + ', '.join('0x%02X' % b for b in code[i:min(i + 12, offset)])
                  for i in range(at, offset, 12)]
        if kind:
            lines.append('\t' + patch(kind, expression))
            at = offset + (2 if kind == 'U16' else 1)

    bss = labelled('bss_user', BASES['bss_user'])
    if m.name == WORK_MODULE:
        # Not exported as PF_WORK: a program can define pf_work instead, and leave this module out
        buffer = m.symbols.get('buffer', (0,) * 4)[1:]
        if m.computed.get('PF_WORK') != WORK_EXPRESSION or buffer != ('A', 0, 'bss_user'):
            fail(m.name, 'PF_WORK is not defined as expected')
        bss.insert(1, '_pf_work::')
    initialized = labelled('', BASES[''])
    head = ['\t.module ' + m.name] + ['\t.globl ' + name for name in sorted(externs)]
    return '\n'.join(head + ['\t.area _INITIALIZED'] + initialized + ['\t.area _INITIALIZER'] + lines
                     + ['\t.area _DATA'] + bss) + '\n'

def main(library, out, work):
    listing = subprocess.check_output(['z88dk-z80nm', '-a', library], text=True)
    modules = parse(listing)
    if not modules:
        sys.exit('sdcclib: no objects in ' + library)
    labels = aliases(modules)
    os.makedirs(work, exist_ok=True)
    objects = []
    # Backwards, because in the order of the alphabet sdldz80 4.6.0 can stop with "Invalid symbol
    # type" or "Header area list overflow", depending on the length of names. run_sdcc.py finds out.
    for name in sorted(modules, reverse=True):
        asm, obj = os.path.join(work, name + '.s'), os.path.join(work, name + '.rel')
        with open(asm, 'w') as f:
            f.write(source(modules[name], labels[name]))
        subprocess.run(['sdasz80', '-o', obj, asm], check=True)
        objects.append(obj)
    if os.path.exists(out):
        os.remove(out)
    subprocess.run(['sdar', '-rc', out] + objects, check=True)

if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
