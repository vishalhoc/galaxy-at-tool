import struct

with open("hostapd_vap", "rb") as f:
    data = f.read()

text_va = 0x400200
text_off = 0x200
text_size = 0x264248

# wpa_driver_nl80211_get_info starts around 0x461fd0?
# Let's find callers of wpa_driver_nl80211_get_info.
# First find where wpa_driver_nl80211_get_info starts.
# Scan backwards from 0x46215c to find function prologue (e.g. stp x29, x30, [sp, ...])
for pc in range(0x46215c, 0x461000, -4):
    off = text_off + (pc - text_va)
    inst = struct.unpack_from("<I", data, off)[0]
    # Check for STP x29, x30, [sp, -N]! (inst & 0xffc07fff) == 0xa9807bfd
    if (inst & 0xffc07fff) == 0xa9807bfd:
        print(f"Function prologue at PC={hex(pc)}: {inst:08x}")
        get_info_pc = pc
        break

# Now search for BL get_info_pc in .text
bl_opcode = 0x94000000
for i in range(0, text_size, 4):
    inst = struct.unpack_from("<I", data, text_off + i)[0]
    pc = text_va + i
    if (inst & 0xfc000000) == bl_opcode:
        imm26 = inst & 0x03ffffff
        if imm26 & (1 << 25):
            imm26 -= (1 << 26)
        target = pc + imm26 * 4
        if target == get_info_pc:
            print(f"BL to get_info from PC={hex(pc)}")
            # Show following instructions (which should check info.error)
            for k in range(0, 15):
                next_pc = pc + k*4
                next_off = text_off + (next_pc - text_va)
                next_inst = struct.unpack_from("<I", data, next_off)[0]
                print(f"   PC {hex(next_pc)}: {next_inst:08x}")
