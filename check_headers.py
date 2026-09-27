import os, re

net_dir = "/root/kernel_m326b/net"
include_dirs = [
    "/root/kernel_m326b/include/uapi",
    "/root/kernel_m326b/include",
    "/root/kernel_m326b/arch/arm64/include/uapi",
    "/root/kernel_m326b/arch/arm64/include"
]

missing = set()
pattern = re.compile(r'#\s*include\s+<([^>]+)>')

for root, _, files in os.walk(net_dir):
    for f in files:
        if f.endswith((".c", ".h")):
            path = os.path.join(root, f)
            with open(path, "r", errors="ignore") as fp:
                for line in fp:
                    m = pattern.search(line)
                    if m:
                        inc = m.group(1)
                        if inc.startswith("linux/netfilter"):
                            found = any(os.path.isfile(os.path.join(inc_dir, inc)) for inc_dir in include_dirs)
                            if not found:
                                missing.add(inc)

for m in sorted(missing):
    print("MISSING:", m)
