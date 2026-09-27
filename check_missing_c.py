import os, re

for subdir in ["net/ipv4/netfilter", "net/ipv6/netfilter"]:
    makefile = f"/root/kernel_m326b/{subdir}/Makefile"
    net_dir = f"/root/kernel_m326b/{subdir}"
    if not os.path.exists(makefile):
        continue
    existing = set(os.listdir(net_dir))
    with open(makefile, "r") as f:
        text = f.read()

    objs = re.findall(r'([a-zA-Z0-9_-]+)\.o', text)
    for obj in set(objs):
        c_file = obj + ".c"
        s_file = obj + ".S"
        if c_file not in existing and s_file not in existing:
            match = [f for f in existing if f.lower() == c_file.lower()]
            if match:
                print(f"[{subdir}] OBJ: {obj} -> Case match on disk: {match}")
