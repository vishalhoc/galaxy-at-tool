import struct

with open("hostapd_vap", "rb") as f:
    data = f.read()

text_va = 0x400200
text_off = 0x200

# Let's inspect instructions at 0x4624d0..0x462550
for pc in range(0x4624d0, 0x462540, 4):
    off = text_off + (pc - text_va)
    inst = struct.unpack_from("<I", data, off)[0]
    print(f"PC {hex(pc)} (off {hex(off)}): {inst:08x}")
