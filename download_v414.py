import urllib.request
import os

BASE = "https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/plain"
TAG = "v4.14.186"
ROOT = "/root/kernel_m326b"

files = [
    "net/netfilter/xt_hl.c",
    "net/netfilter/xt_dscp.c",
    "net/netfilter/xt_rateest.c",
    "net/netfilter/xt_tcpmss.c",
    "include/uapi/linux/netfilter/xt_DSCP.h",
    "include/uapi/linux/netfilter/xt_dscp.h",
    "include/uapi/linux/netfilter/xt_RATEEST.h",
    "include/uapi/linux/netfilter/xt_rateest.h",
    "include/uapi/linux/netfilter/xt_TCPMSS.h",
    "include/uapi/linux/netfilter/xt_tcpmss.h",
    "include/uapi/linux/netfilter/xt_MARK.h",
    "include/uapi/linux/netfilter/xt_mark.h",
    "include/uapi/linux/netfilter_ipv4/ipt_TTL.h",
    "include/uapi/linux/netfilter_ipv4/ipt_ttl.h",
    "include/uapi/linux/netfilter_ipv6/ip6t_HL.h",
    "include/uapi/linux/netfilter_ipv6/ip6t_hl.h",
]

for rel_path in files:
    url = f"{BASE}/{rel_path}?h={TAG}"
    dest = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print(f"Fetching {rel_path}...")
    req = urllib.request.Request(url, headers={'User-Agent': 'curl/7.68.0'})
    with urllib.request.urlopen(req) as resp:
        content = resp.read()
    with open(dest, "wb") as f:
        f.write(content)
    print(f"  -> Saved {len(content)} bytes to {dest}")

print("All files fetched successfully from v4.14.186!")
