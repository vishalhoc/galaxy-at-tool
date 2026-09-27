import struct
import capstone

with open("droidspaces_bin", "rb") as f:
    data = f.read()

# Target string at 0x4def0
# Let's inspect sections in droidspaces_bin
e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags, e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHIQQQIHHHHHH", data, 16)
shstrtab_hdr_offset = e_shoff + e_shstrndx * e_shentsize
sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link, sh_info, sh_addralign, sh_entsize = struct.unpack_from("<IIQQQQIIQQ", data, shstrtab_hdr_offset)
shstrtab = data[sh_offset:sh_offset+sh_size]

sections = []
for i in range(e_shnum):
    s_offset = e_shoff + i * e_shentsize
    sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link, sh_info, sh_addralign, sh_entsize = struct.unpack_from("<IIQQQQIIQQ", data, s_offset)
    name_end = shstrtab.find(b"\0", sh_name)
    sec_name = shstrtab[sh_name:name_end].decode()
    sections.append((sec_name, sh_addr, sh_offset, sh_size))

str_offset = 0x4def0
for sec_name, sh_addr, sh_offset, sh_size in sections:
    if sh_offset <= str_offset < sh_offset + sh_size:
        str_va = sh_addr + (str_offset - sh_offset)
        print(f"String VA: {hex(str_va)} in section {sec_name}")

# Also find "ipc" string
ipc_offset = data.find(b"ipc\0", str_offset - 20)
print("ipc offset:", hex(ipc_offset))

# Let's check CLONE_NEWIPC = 0x08000000 in .text
CLONE_NEWIPC = 0x08000000
text_sec = [s for s in sections if s[0] == ".text"][0]
print(".text sec:", text_sec)
text_data = data[text_sec[2] : text_sec[2] + text_sec[3]]

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
# In AArch64, mov w0, #0x08000000 or orr with 0x08000000
# 0x08000000 = bit 27
# Scan for instructions loading or testing 0x08000000
for i in range(0, len(text_data), 4):
    inst = struct.unpack_from("<I", text_data, i)[0]
    # Check MOV / MOVZ with 0x800, lsl 16 -> 0x52900000 (movz wN, #0x800, lsl #16 is 0x08000000)
    # 0x08000000: imm16 = 0x800, hw = 1 (lsl 16)
    # MOVZ Rd, #0x800, LSL #16 -> 01010010 1 01 0000100000000 Rd
    # 0x52a10000 ...
    pc = text_sec[1] + i
    # Let's disassemble instructions that call unshare (syscall 97 or unshare())
    # Or search for string /proc/self/ns/ipc or unshare
