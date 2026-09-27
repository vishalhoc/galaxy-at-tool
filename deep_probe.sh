#!/system/bin/sh
echo "====== MODEM & NETWORK DEEP INVESTIGATION ======"
echo "Device: $(getprop ro.product.model)"
echo "Android: $(getprop ro.build.version.release)"
echo "Baseband: $(getprop gsm.version.baseband)"
echo "Build: $(getprop ro.build.display.id)"
echo ""

echo "====== TELEPHONY PROPS ======"
getprop | grep -iE "ril|telephony|radio|modem|lte|volte|vowifi|nr|5g|4g|band|data|sim|imei" | sort

echo ""
echo "====== NETWORK INTERFACES ======"
ip link show
echo ""
ip addr show

echo ""
echo "====== WIFI INFO ======"
getprop | grep -iE "wifi|wlan|hotspot|ap\." | sort
dumpsys wifi 2>/dev/null | head -60

echo ""
echo "====== TELEPHONY MANAGER ======"
dumpsys telephony.registry 2>/dev/null | head -80

echo ""
echo "====== PHONE SERVICE ======"
dumpsys phone 2>/dev/null | head -100

echo ""
echo "====== NETWORK POLICY ======"
dumpsys netpolicy 2>/dev/null | head -40

echo ""
echo "====== CONNECTIVITY ======"
dumpsys connectivity 2>/dev/null | grep -iE "network|type|state|active|capab" | head -40

echo ""
echo "====== IMS SERVICE ======"
dumpsys ims 2>/dev/null | head -80

echo ""
echo "====== CARRIER CONFIG ======"
dumpsys carrier_config 2>/dev/null | head -60

echo ""
echo "====== AVAILABLE AT COMMANDS (from whitelist) ======"
getprop | grep -iE "at_" | sort

echo ""
echo "====== MODEM FILES ======"
ls -la /dev/umts_* 2>/dev/null
ls -la /dev/ttyC* 2>/dev/null
ls -la /dev/ttyS* 2>/dev/null
ls -la /dev/mhi* 2>/dev/null
ls -la /dev/socket/rild* 2>/dev/null
ls -la /dev/socket/ril* 2>/dev/null

echo ""
echo "====== RIL SOCKETS ======"
ls -la /dev/socket/ | grep -iE "ril|rild|radio|at|modem|ims"

echo ""
echo "====== KERNEL MODEM MODULES ======"
cat /proc/modules | grep -iE "modem|ril|ccci|dpmaif|mtk|mbim"

echo ""
echo "====== BAND INFO ======"
service call phone 126 2>/dev/null | head -5
dumpsys phone 2>/dev/null | grep -iE "band|frequency|arfcn|earfcn|nrarfcn|lte|nr|umts|gsm" | head -30

echo ""
echo "====== HOTSPOT/TETHERING ======"
dumpsys tethering 2>/dev/null | head -60

echo ""
echo "====== WIFI AP CONFIG ======"
dumpsys wifip2p 2>/dev/null | head -30

echo ""
echo "====== NETD STATUS ======"
dumpsys netd 2>/dev/null | head -40

echo ""
echo "====== IPTABLES ======"
iptables -L -v -n 2>/dev/null | head -40
iptables -t nat -L -v -n 2>/dev/null | head -20

echo ""
echo "====== KERNEL CONFIG USB/ETH ======"
zcat /proc/config.gz 2>/dev/null | grep -iE "CONFIG_USB_NET|CONFIG_NET_|CONFIG_WIFI|CONFIG_NL80211|CONFIG_HOSTAP" | head -30

echo ""
echo "====== DONE ======"
