#!/system/bin/sh
# Compare USB ethernet adapter state
# Run once with working adapter, once with RTL8156

echo "=============================="
echo " USB Ethernet Adapter Snapshot"
echo " $(date)"
echo "=============================="

echo ""
echo "=== NETWORK INTERFACES ==="
ls /sys/class/net/

echo ""
echo "=== ALL USB DEVICES ==="
for d in /sys/bus/usb/devices/*/; do
    vid=$(cat "${d}idVendor" 2>/dev/null)
    pid=$(cat "${d}idProduct" 2>/dev/null)
    prod=$(cat "${d}product" 2>/dev/null)
    mfr=$(cat "${d}manufacturer" 2>/dev/null)
    cls=$(cat "${d}bDeviceClass" 2>/dev/null)
    speed=$(cat "${d}speed" 2>/dev/null)
    drv=$(readlink "${d}driver" 2>/dev/null | awk -F/ '{print $NF}')
    if [ -n "$vid" ]; then
        echo "  [${vid}:${pid}] $mfr - $prod | class=$cls speed=${speed}M driver=$drv"
    fi
done

echo ""
echo "=== IP ADDRESSES ==="
ip addr show

echo ""
echo "=== ROUTING TABLES ==="
ip route show
echo "--- table wlan0 ---"
ip route show table wlan0 2>/dev/null
echo "--- table eth0 ---"
ip route show table eth0 2>/dev/null

echo ""
echo "=== IP RULES ==="
ip rule list

echo ""
echo "=== DHCPCD STATUS ==="
ls /system/etc/dhcpcd/ 2>/dev/null
cat /system/etc/dhcpcd/dhcpcd.conf 2>/dev/null | head -20

echo ""
echo "=== ANDROID FEATURES ==="
pm list features 2>/dev/null | grep -iE "ethernet|usb|net"

echo ""
echo "=== ANDROID NETWORK PROPS ==="
getprop | grep -iE "ethernet|eth|usb.net|tether" 2>/dev/null

echo ""
echo "=== CONNECTIVITY SERVICE ==="
dumpsys connectivity 2>/dev/null | grep -iE "eth|usb0|ETHERNET" | head -20

echo ""
echo "=== ETHERNET MANAGER ==="
dumpsys ethernet 2>/dev/null | head -40

echo ""
echo "=== LOGCAT NET ==="
logcat -d 2>/dev/null | grep -iE "ethernet|EthernetManager|usb0|dhcp|r8152" | tail -30

echo "=============================="
echo " DONE"
echo "=============================="
