#!/system/bin/sh
# Galaxy M32 5G - Root AT Command Investigator
# Sends AT commands directly via /dev/socket/meta-atci (bypasses PACM)
# Usage: run as root via: adb shell su -c "sh /data/local/tmp/at_root_probe.sh"

ADB_AT() {
    CMD="$1"
    echo ">>> AT$CMD"
    # Method 1: via meta-atci socket (bypasses PACM completely)
    echo -e "AT$CMD\r\n" | timeout 3 socat - UNIX-CONNECT:/dev/socket/meta-atci 2>/dev/null
    echo "---"
    sleep 0.3
}

echo "============================="
echo " Galaxy AT Root Investigator"
echo " Device: $(getprop ro.product.model)"
echo " Android: $(getprop ro.build.version.release)"
echo " Baseband: $(getprop gsm.version.baseband)"
echo " Kernel: $(uname -r)"
echo "============================="
echo ""

echo "[1] Basic AT Ping"
ADB_AT ""

echo "[2] Error mode"
ADB_AT "+CMEE=2"

echo "[3] CLAC (list all commands)"
ADB_AT "+CLAC"

echo "[4] CAVIMS (IMS registration)"
ADB_AT "+CAVIMS?"

echo "[5] IMS status"
ADB_AT "+IMS?"

echo "[6] VoLTE status"
ADB_AT "+VOLTE?"

echo "[7] EIMS"
ADB_AT "+EIMS?"

echo "[8] ECAVIMS"
ADB_AT "+ECAVIMS?"

echo "[9] Network registration"
ADB_AT "+CREG?"

echo "[10] EPS registration"
ADB_AT "+CEREG?"

echo "[11] GPRS registration"
ADB_AT "+CGREG?"

echo "[12] Signal quality"
ADB_AT "+CSQ"

echo "[13] Operator"
ADB_AT "+COPS?"

echo "[14] IMEI"
ADB_AT "+GSN"

echo "[15] IMSI"
ADB_AT "+CIMI"

echo "[16] Battery"
ADB_AT "+CBC"

echo "[17] Clock"
ADB_AT "+CCLK?"

echo "[18] SMSC"
ADB_AT "+CSCA?"

echo "[19] Samsung DevConInfo"
ADB_AT "+DEVCONINFO"

echo "[20] IMS config"
ADB_AT "*MIMSCFG?"

echo "[21] Carrier ID"
ADB_AT "+SCAPTURE"

echo "Done."
