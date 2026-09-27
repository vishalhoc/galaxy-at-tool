#!/system/bin/sh
# Find at_distributor PID and context
ATD_PID=$(ps -A | awk '/at_dist/{print $2}')
echo "at_distributor PID: $ATD_PID"
if [ -n "$ATD_PID" ]; then
    echo "SELinux context:"
    cat /proc/$ATD_PID/attr/current
    echo ""
    echo "Open file descriptors (modem handles):"
    ls -la /proc/$ATD_PID/fd/ 2>/dev/null | awk '/ttyC|umts|ttyGS/{print}'
fi

# Try nsenter into at_distributor namespace and write AT command
echo ""
echo "--- Attempting nsenter into at_distributor ---"
if [ -n "$ATD_PID" ]; then
    nsenter -t $ATD_PID --mount --pid -- sh -c "printf 'AT+CSQ\r\n' > /dev/ttyC_AT && echo NSENTER_WRITE_OK" 2>&1
fi

# Try writing via /proc/PID/root
echo ""
echo "--- Alternative: write via proc ---"
if [ -n "$ATD_PID" ]; then
    echo -e "AT+CSQ\r\n" > /proc/$ATD_PID/../../../dev/ttyC_AT 2>&1
fi
