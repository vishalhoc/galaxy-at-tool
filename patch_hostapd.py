import struct
import capstone

with open("hostapd_vap", "rb") as f:
    data = bytearray(f.read())

text_va = 0x400200
text_off = 0x200

# Patch 1: connect capability check at 0x4623e4
off_branch = text_off + (0x4623e4 - text_va)
old_inst = struct.unpack_from("<I", data, off_branch)[0]
assert old_inst == 0x372febc0, f"Expected 0x372febc0, got {hex(old_inst)}"
delta = 0x46215c - 0x4623e4
imm26 = (delta >> 2) & 0x03ffffff
b_inst = 0x14000000 | imm26
struct.pack_into("<I", data, off_branch, b_inst)

# Patch 2: error bit set at 0x4623fc
off_orr = text_off + (0x4623fc - text_va)
nop_inst = 0xd503201f
struct.pack_into("<I", data, off_orr, nop_inst)

# Patch 3: if_nametoindex socket domain at 0x64e8b4 (file offset 0x24e8b4)
# Change AF_UNIX (1) to AF_INET (2)
off_sock = text_off + (0x64e8b4 - text_va)
old_sock = struct.unpack_from("<I", data, off_sock)[0]
assert old_sock == 0x52800020, f"Expected 0x52800020, got {hex(old_sock)}"
# mov w0, #2: 0x52800040
new_sock = 0x52800040
struct.pack_into("<I", data, off_sock, new_sock)

print(f"Patched 0x4623e4 -> {b_inst:08x}")
print(f"Patched 0x4623fc -> {nop_inst:08x}")
print(f"Patched 0x64e8b4 -> {new_sock:08x}")

with open("hostapd_patched", "wb") as f:
    f.write(data)

print("Saved hostapd_patched successfully!")
