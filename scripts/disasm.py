import sys, struct
from capstone import *

def load(path):
    f = open(path, 'rb').read()
    e_shoff = struct.unpack_from('<I', f, 0x20)[0]
    e_shentsize = struct.unpack_from('<H', f, 0x2e)[0]
    e_shnum = struct.unpack_from('<H', f, 0x30)[0]
    e_phoff = struct.unpack_from('<I', f, 0x1c)[0]
    e_phnum = struct.unpack_from('<H', f, 0x2c)[0]
    segs = []
    for i in range(e_phnum):
        off = e_phoff + i * 32
        p_type, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz = struct.unpack_from('<IIIIII', f, off)
        if p_type == 1 and p_filesz:
            segs.append((p_vaddr, p_offset, p_filesz))
    syms = {}
    segs0 = segs
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        name, stype, flags, addr, soff, size, link, info, align, entsize = struct.unpack_from('<IIIIIIIIII', f, off)
        if stype == 11:  # dynsym
            sh_link = struct.unpack_from('<IIIIIIIIII', f, e_shoff + link * e_shentsize)
            stroff = sh_link[4]
            stroff_off = stroff
            for v, o, s in segs0:
                if v <= stroff < v + s:
                    stroff_off = o + (stroff - v)
            n = size // 16
            for k in range(n):
                so = soff + k * 16
                nm, val, sz, inf, oth, shn = struct.unpack_from('<IIIBBH', f, so)
                if nm:
                    s = f[stroff_off + nm:stroff_off + nm + 200].split(b'\0')[0].decode('utf-8', 'ignore')
                    syms.setdefault(val & ~1, s)
    return f, segs, syms

def va2off(segs, va):
    for v, o, s in segs:
        if v <= va < v + s:
            return o + (va - v)
    return None

path = sys.argv[1]
start = int(sys.argv[2], 16)
length = int(sys.argv[3])
thumb = len(sys.argv) > 4 and sys.argv[4] == 'thumb'
f, segs, syms = load(path)
off = va2off(segs, start & ~1)
if off is None:
    print('bad va'); sys.exit(1)
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if thumb else CS_MODE_ARM)
md.detail = True
code = f[off:off + length]
for ins in md.disasm(code, start & ~1):
    note = ''
    if ins.mnemonic in ('bl', 'blx') and ins.operands and ins.operands[0].type == CS_OP_IMM:
        t = ins.operands[0].imm
        note = '  -> ' + syms.get(t, 'sub_%x' % t)
    elif ins.mnemonic in ('ldr', 'add', 'mov') and 'pc' in ins.op_str:
        note = '   [pc-relative]'
    print('%08x: %-10s %-24s%s' % (ins.address, ins.mnemonic, ins.op_str, note))
