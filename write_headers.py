tcpmss = """/* SPDX-License-Identifier: GPL-2.0 WITH Linux-syscall-note */
#ifndef _XT_TCPMSS_H
#define _XT_TCPMSS_H

#include <linux/types.h>

struct xt_tcpmss_info {
	__u16 mss;
};

#define XT_TCPMSS_CLAMP_PMTU 0xffff

#endif /* _XT_TCPMSS_H */
"""

rateest = """/* SPDX-License-Identifier: GPL-2.0 WITH Linux-syscall-note */
#ifndef _XT_RATEEST_TARGET_H
#define _XT_RATEEST_TARGET_H

#include <linux/types.h>
#include <linux/if.h>

struct xt_rateest_target_info {
	char			name[IFNAMSIZ];
	__s8			interval;
	__u8		ewma_log;

	/* Used internally by the kernel */
	struct xt_rateest	*est __attribute__((aligned(8)));
};

#endif /* _XT_RATEEST_TARGET_H */
"""

ipt_ttl = """/* SPDX-License-Identifier: GPL-2.0 WITH Linux-syscall-note */
#ifndef _IPT_TTL_TARGET_H
#define _IPT_TTL_TARGET_H

#include <linux/types.h>

enum {
	IPT_TTL_SET = 0,
	IPT_TTL_INC,
	IPT_TTL_DEC
};

#define IPT_TTL_MAXMODE	IPT_TTL_DEC

struct ipt_TTL_info {
	__u8	mode;
	__u8	ttl;
};

#endif
"""

ip6t_hl = """/* SPDX-License-Identifier: GPL-2.0 WITH Linux-syscall-note */
#ifndef _IP6T_HL_TARGET_H
#define _IP6T_HL_TARGET_H

#include <linux/types.h>

enum {
	IP6T_HL_SET = 0,
	IP6T_HL_INC,
	IP6T_HL_DEC
};

#define IP6T_HL_MAXMODE	IP6T_HL_DEC

struct ip6t_HL_info {
	__u8	mode;
	__u8	hop_limit;
};

#endif
"""

with open("/root/kernel_m326b/include/uapi/linux/netfilter/xt_TCPMSS.h", "w") as f:
    f.write(tcpmss)

with open("/root/kernel_m326b/include/uapi/linux/netfilter/xt_RATEEST.h", "w") as f:
    f.write(rateest)

with open("/root/kernel_m326b/include/uapi/linux/netfilter_ipv4/ipt_TTL.h", "w") as f:
    f.write(ipt_ttl)

with open("/root/kernel_m326b/include/uapi/linux/netfilter_ipv6/ip6t_HL.h", "w") as f:
    f.write(ip6t_hl)

print("All 4 missing headers successfully written!")
