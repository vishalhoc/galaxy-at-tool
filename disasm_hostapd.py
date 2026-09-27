import capstone

with open("hostapd_vap", "rb") as f:
    data = f.read()

text_va = 0x400200
text_off = 0x200

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)

# Disassemble end of get_info: 0x462440 to 0x462470
code = data[text_off + (0x462440 - text_va) : text_off + (0x462470 - text_va)]
for i in md.disasm(code, 0x462440):
    print(f"0x{i.address:x}: {i.mnemonic:10s} {i.op_str}")
