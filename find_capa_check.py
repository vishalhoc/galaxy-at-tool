import struct

with open("hostapd_vap", "rb") as f:
    data = f.read()

text_va = 0x400200
text_off = 0x200
text_size = 0x264248
text_data = data[text_off:text_off+text_size]

target_va = 0x6814df
target_page = target_va & ~0xfff
target_off = target_va & 0xfff

print(f"Target VA: {hex(target_va)}, page: {hex(target_page)}, off: {hex(target_off)}")

found_insts = []
for i in range(0, text_size, 4):
    inst = struct.unpack_from("<I", text_data, i)[0]
    pc = text_va + i
    # Check if ADRP: (inst & 0x9f000000) == 0x90000000
    if (inst & 0x9f000000) == 0x90000000:
        immlo = (inst >> 29) & 0x3
        immhi = (inst >> 5) & 0x7ffff
        imm = (immhi << 2) | immlo
        if imm & (1 << 20):
            imm -= (1 << 21)
        page = (pc & ~0xfff) + (imm << 12)
        rd = inst & 0x1f
        if page == target_page:
            # Check within next 4 instructions for ADD with target_off
            for k in range(1, 5):
                if i + k*4 >= text_size:
                    break
                next_inst = struct.unpack_from("<I", text_data, i + k*4)[0]
                if (next_inst & 0xff800000) == 0x91000000:
                    rn = (next_inst >> 5) & 0x1f
                    imm12 = (next_inst >> 10) & 0xfff
                    if rn == rd and imm12 == target_off:
                        print(f"Found match at PC={hex(pc)} (file offset {hex(text_off + i)}) with ADD at +{k*4}")
                        found_insts.append((i, k))

print(f"Total matches: {len(found_insts)}")

# Let's inspect context around matches
for match_idx, k in found_insts:
    print(f"\n--- Context around PC={hex(text_va + match_idx)} ---")
    start = max(0, match_idx - 80)
    end = min(text_size, match_idx + 80)
    for j in range(start, end, 4):
        inst = struct.unpack_from("<I", text_data, j)[0]
        cur_pc = text_va + j
        marker = "==>" if j == match_idx else "   "
        print(f"{marker} PC {hex(cur_pc)} (off {hex(text_off + j)}): {inst:08x}")
