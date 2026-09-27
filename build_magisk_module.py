import os
import shutil
import zipfile

base_dir = "magisk_module"
if os.path.exists(base_dir):
    shutil.rmtree(base_dir)

os.makedirs(f"{base_dir}/META-INF/com/google/android", exist_ok=True)
os.makedirs(f"{base_dir}/files", exist_ok=True)

# 1. module.prop
with open(f"{base_dir}/module.prop", "w", encoding="utf-8", newline="\n") as f:
    f.write("""id=virtualap_m326b_fix
name=VirtualAP Fix for Samsung M32 5G (MT6853)
version=v1.0
versionCode=100
author=Antigravity
description=Fixes VirtualAP on Samsung Galaxy M32 5G (SM-M326B / Dimensity 720). Patches hostapd AF_INET socket & SME check, and adds MTK phy-level interface fallback.
""")

# 2. customize.sh
with open(f"{base_dir}/customize.sh", "w", encoding="utf-8", newline="\n") as f:
    f.write("""ui_print "***********************************************"
ui_print "*   VirtualAP Fix for Samsung Galaxy M32 5G   *"
ui_print "*       Device: SM-M326B (MT6853 / Dimensity) *"
ui_print "***********************************************"

ui_print "- Creating VirtualAP runtime directories..."
mkdir -p /data/local/virtualap/bin
mkdir -p /data/local/virtualap/logs
mkdir -p /data/local/virtualap/run

ui_print "- Installing patched hostapd (AF_INET + SME bypass)..."
cp -f "$MODPATH/files/hostapd_patched" /data/local/virtualap/bin/hostapd
chmod 755 /data/local/virtualap/bin/hostapd
chown 0:0 /data/local/virtualap/bin/hostapd

ui_print "- Installing updated start-ap script..."
cp -f "$MODPATH/files/start-ap" /data/local/tmp/start-ap
chmod 755 /data/local/tmp/start-ap

if [ -d "/data/data/com.virtualap.app/files/backend" ]; then
    ui_print "- Updating com.virtualap.app backend..."
    cp -f "$MODPATH/files/start-ap" /data/data/com.virtualap.app/files/backend/start-ap
    APP_UID=$(stat -c %u /data/data/com.virtualap.app/files/backend 2>/dev/null || echo "10301")
    chown "$APP_UID:$APP_UID" /data/data/com.virtualap.app/files/backend/start-ap
    chmod 700 /data/data/com.virtualap.app/files/backend/start-ap
fi

ui_print "- Setting file permissions..."
set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm "$MODPATH/service.sh" 0 0 0755
set_perm "$MODPATH/files/hostapd_patched" 0 0 0755
set_perm "$MODPATH/files/start-ap" 0 0 0755

ui_print "- Done! VirtualAP is ready to use."
""")

# 3. service.sh
with open(f"{base_dir}/service.sh", "w", encoding="utf-8", newline="\n") as f:
    f.write("""#!/system/bin/sh
# Late-start service to ensure VirtualAP backend stays patched after app launches or updates

sleep 10

# Ensure hostapd is patched in /data/local/virtualap/bin
if [ -f "/data/adb/modules/virtualap_m326b_fix/files/hostapd_patched" ]; then
    mkdir -p /data/local/virtualap/bin
    cp -f "/data/adb/modules/virtualap_m326b_fix/files/hostapd_patched" /data/local/virtualap/bin/hostapd 2>/dev/null
    chmod 755 /data/local/virtualap/bin/hostapd 2>/dev/null
    chown 0:0 /data/local/virtualap/bin/hostapd 2>/dev/null
fi

# Ensure start-ap is patched in VirtualAP app backend
if [ -d "/data/data/com.virtualap.app/files/backend" ] && [ -f "/data/adb/modules/virtualap_m326b_fix/files/start-ap" ]; then
    cp -f "/data/adb/modules/virtualap_m326b_fix/files/start-ap" /data/data/com.virtualap.app/files/backend/start-ap 2>/dev/null
    APP_UID=$(stat -c %u /data/data/com.virtualap.app/files/backend 2>/dev/null || echo "10301")
    chown "$APP_UID:$APP_UID" /data/data/com.virtualap.app/files/backend/start-ap 2>/dev/null
    chmod 700 /data/data/com.virtualap.app/files/backend/start-ap 2>/dev/null
fi
""")

# 4. updater-script
with open(f"{base_dir}/META-INF/com/google/android/updater-script", "w", encoding="utf-8", newline="\n") as f:
    f.write("#MAGISK\n")

# 5. update-binary
with open(f"{base_dir}/META-INF/com/google/android/update-binary", "w", encoding="utf-8", newline="\n") as f:
    f.write("""#!/sbin/sh
#################
# Magisk Module #
#################
umask 022
# Load util_functions.sh
[ -f /data/adb/magisk/util_functions.sh ] || exit 1
. /data/adb/magisk/util_functions.sh
# Run the installer
install_module
exit 0
""")

# 6. Copy hostapd_patched and start-ap.sh
shutil.copyfile("hostapd_patched", f"{base_dir}/files/hostapd_patched")
shutil.copyfile("start-ap.sh", f"{base_dir}/files/start-ap")

# 7. Create flashable zip
zip_name = "virtualap_m326b_fix.zip"
with zipfile.ZipFile(zip_name, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, base_dir)
            zf.write(full_path, rel_path)

print(f"Created {zip_name} (size: {os.path.getsize(zip_name)} bytes) successfully!")
