#!/system/bin/sh
# Galaxy AT Tool - Direct ttyC_AT access via shell
# Bypasses PACM completely. Must run as root with proper SELinux context.
# Push to /data/local/tmp/ and run: adb shell su 0 sh /data/local/tmp/at_shell.sh

TTYC="/dev/ttyC_AT"

send_at() {
    CMD="$1"
    TIMEOUT="${2:-3}"
    echo ">>> AT${CMD}"
    
    # Open ttyC_AT for read/write using exec
    exec 3<>"$TTYC" 2>/dev/null
    if [ $? -ne 0 ]; then
        echo "  ERROR: Cannot open $TTYC (SELinux may be blocking)"
        return 1
    fi
    
    # Send command
    printf "AT%s\r\n" "$CMD" >&3
    
    # Read response with timeout
    RESP=""
    END=$(($(date +%s) + TIMEOUT))
    while [ $(date +%s) -lt $END ]; do
        read -t 1 LINE <&3 2>/dev/null
        if [ -n "$LINE" ]; then
            RESP="$RESP$LINE"
            echo "  $LINE"
            case "$LINE" in
                *OK*|*ERROR*) break ;;
            esac
        fi
    done
    
    exec 3>&-
    echo ""
}

echo "=============================="
echo "Galaxy AT ttyC_AT Shell"
echo "Device: $(getprop ro.product.model)"  
echo "Root: $(id)"
echo "SELinux: $(getenforce)"
echo "ttyC_AT: $(ls -laZ $TTYC 2>/dev/null)"
echo "=============================="
echo ""

echo "=== BYPASS TEST: Commands Blocked by PACM ==="
echo ""

send_at "" 2         # Ping
send_at "+CMEE=2" 2  # Verbose errors
send_at "+CLAC" 5    # List all supported commands  
send_at "+CSQ" 3     # Signal
send_at "+CREG?" 3   # Network reg
send_at "+CEREG?" 3  # EPS reg
send_at "+CGREG?" 3  # GPRS reg
send_at "+IMS?" 3    # IMS status  
send_at "+VOLTE?" 3  # VoLTE
send_at "+CAVIMS?" 3 # CAVIMS
send_at "+EIMS?" 3   # EIMS
send_at "+ECAVIMS?" 3
send_at "+CIMI" 3    # IMSI
send_at "+GSN" 3     # IMEI
send_at "+CBC" 3     # Battery
send_at "+CSCA?" 3   # SMSC
send_at "+DEVCONINFO" 8  # Samsung device info
send_at "*MIMSCFG?" 3    # IMS config
send_at "+CCFC=4,2" 3    # Call forwarding
send_at "+CCWA?" 3       # Call waiting
send_at "+CLIR?" 3       # CLIR

echo "=============================="
echo "Done."
