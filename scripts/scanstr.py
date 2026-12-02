import sys, struct
from capstone import *

path = sys.argv[1]
targets = [int(x, 16) for x in sys.argv[2].split(',')]
f = open(path, 'rb').read()
e_phoff = struct.unpack_from('<I', f, 0x1c)[0]
e_phnum = struct.unpack_from('<H', f, 0x2c)[0]
segs = []
for i in range(e_phnum):
    off = e_phoff + i * 32
    p_type, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_flags, p_align = struct.unpack_from('<IIIIIIII', f, off)
    if p_type == 1 and p_filesz:
        segs.append((p_vaddr, p_offset, p_filesz, p_memsz))

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
md.detail = True
for v, o, fs, ms in segs:
    for ins in md.disasm(f[o:o + fs], v):
        if not ins.mnemonic.startswith(('str', 'ldr')):
            continue
        for t in targets:
            if ('#0x%x' % t) in ins.op_str:
                print('%08x: %s %s' % (ins.address, ins.mnemonic, ins.op_str))
