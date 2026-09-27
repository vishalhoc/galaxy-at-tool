#!/system/bin/sh
# Fix RTL8156 (usb0) → rename to eth0 so Samsung EthernetManager detects it
# Samsung only tracks interfaces matching regex: eth\d+
# Run after plugging in RTL8156 adapter

LOG="/data/local/tmp/usbeth.log"
log() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOG"; }

log "=== RTL8156 eth0 Fix ==="

# Check if usb0 exists
if ip link show usb0 > /dev/null 2>&1; then
    log "Found usb0 - renaming to eth0..."
    ip link set usb0 down
    ip link set usb0 name eth0
    ip link set eth0 up
    log "Renamed usb0 → eth0"
elif ip link show eth0 > /dev/null 2>&1; then
    log "eth0 already exists"
    ip link set eth0 up
else
    log "ERROR: No usb0 or eth0 found. Is the adapter plugged in?"
    exit 1
fi

# Show result
sleep 1
log "=== eth0 status ==="
ip link show eth0
ip addr show eth0
log "=== Samsung EthernetManager should now detect eth0 ==="
log "Check Settings → Connections → Ethernet"
log "=== DONE ==="
