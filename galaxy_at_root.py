"""
Galaxy AT Tool - ADB Root Mode Backend
Bypasses Samsung PACM restrictions on rooted devices by:
1. Using /dev/socket/meta-atci (Samsung META AT Command Interface)
2. Direct write to /dev/ttyC_AT (hardware modem AT port)
3. Using at_distributor controlled channel

Device: Samsung Galaxy M32 5G (SM-M326B)
"""

import subprocess
import time
import threading
import os
import sys

ADB_PATH = r"C:\SamFwTool\data\adb.exe"


# ─── ADB helpers ──────────────────────────────────────────────────────────────

def adb(cmd, timeout=10):
    """Run an adb shell command and return stdout."""
    try:
        result = subprocess.run(
            [ADB_PATH, "shell"] + cmd if isinstance(cmd, list) else [ADB_PATH, "shell", cmd],
            capture_output=True, text=True, timeout=timeout
        )
        return (result.stdout + result.stderr).strip()
    except subprocess.TimeoutExpired:
        return "(timeout)"
    except Exception as e:
        return f"(error: {e})"


def adb_root(cmd, timeout=15):
    """Run adb shell command as root via su -c."""
    return adb(f'su -c "{cmd}"', timeout=timeout)


def check_adb_connected():
    """Check if a device is connected via ADB."""
    try:
        result = subprocess.run(
            [ADB_PATH, "devices"],
            capture_output=True, text=True, timeout=5
        )
        lines = result.stdout.strip().split('\n')
        devices = [l for l in lines[1:] if l.strip() and 'device' in l and 'List' not in l]
        return len(devices) > 0, [l.split('\t')[0] for l in devices]
    except Exception as e:
        return False, []


# ─── PACM Bypass Methods ──────────────────────────────────────────────────────

def send_at_via_ttyC_AT(cmd, timeout=3):
    """
    Method 1: Write AT command directly to /dev/ttyC_AT (hardware modem port).
    This bypasses the USB serial path (ttyGS0) and PACM completely.
    Requires root + SELinux context adjustment.
    """
    at_cmd = f"AT{cmd}\\r\\n"
    # Write via shell process running as radio context
    script = f"""
chmod 666 /dev/ttyC_AT 2>/dev/null
echo -e '{at_cmd}' > /dev/ttyC_AT &
sleep {timeout}
timeout {timeout} cat /dev/ttyC_AT 2>/dev/null | head -20
"""
    return adb_root(script.strip().replace('\n', '; '), timeout=timeout+3)


def send_at_via_meta_atci(cmd, timeout=5):
    """
    Method 2: Connect to /dev/socket/meta-atci (Samsung META AT interface).
    This is used internally by Samsung's test software - bypasses PACM.
    """
    at_cmd = f"AT{cmd}\\r\\n"
    # Use nc to talk to the meta-atci unix socket
    script = f"echo -e '{at_cmd}' | timeout {timeout} nc -U /dev/socket/meta-atci 2>&1 | head -20"
    return adb_root(script, timeout=timeout+3)


def send_at_via_umts_router(cmd, timeout=5):
    """
    Method 3: Use /dev/umts_router for direct Shannon CP communication.
    """
    at_cmd = f"AT{cmd}\\r\\n"
    script = f"echo -e '{at_cmd}' > /dev/umts_router && timeout {timeout} cat /dev/umts_router 2>&1 | head -10"
    return adb_root(script, timeout=timeout+3)


def send_at_best_effort(cmd, timeout=5):
    """
    Try all bypass methods and return the best response.
    """
    methods = [
        ("meta-atci socket", send_at_via_meta_atci),
        ("ttyC_AT direct", send_at_via_ttyC_AT),
        ("umts_router", send_at_via_umts_router),
    ]
    for method_name, fn in methods:
        try:
            result = fn(cmd, timeout=timeout)
            if result and "Permission denied" not in result and "error" not in result.lower()[:20]:
                return method_name, result
        except Exception:
            continue
    return "all_failed", f"All bypass methods failed for AT{cmd}"


# ─── Investigation Functions ──────────────────────────────────────────────────

def get_device_info_adb():
    """Collect full device info via ADB."""
    props = {
        "Model": "getprop ro.product.model",
        "Brand": "getprop ro.product.brand",
        "Device": "getprop ro.product.device",
        "Android Version": "getprop ro.build.version.release",
        "Build ID": "getprop ro.build.id",
        "Baseband": "getprop gsm.version.baseband",
        "RIL Version": "getprop gsm.version.ril-impl",
        "Kernel": "uname -r",
        "SELinux": "getenforce",
        "Root": "id",
        "Magisk": "magisk -V 2>/dev/null || echo 'not found'",
        "ABI": "getprop ro.product.cpu.abi",
        "RAM (kB)": "grep MemTotal /proc/meminfo | awk '{print $2}'",
        "Storage": "df /data | tail -1 | awk '{print $2\" total, \"$4\" free\"}'",
    }
    results = {}
    for name, cmd in props.items():
        results[name] = adb_root(cmd)
    return results


def investigate_pacm():
    """Deep investigation of the PACM restriction system."""
    report = []

    report.append("═══ PACM INVESTIGATION REPORT ═══")
    report.append(f"Device: {adb_root('getprop ro.product.model')}")
    report.append(f"Android: {adb_root('getprop ro.build.version.release')}")
    report.append(f"Baseband: {adb_root('getprop gsm.version.baseband')}")
    report.append("")

    # PACM files
    report.append("─── PACM System Files ───")
    report.append(adb_root("find /system /vendor -name '*pacm*' 2>/dev/null"))
    report.append("")

    # PACM socket
    report.append("─── PACM Socket ───")
    report.append(adb_root("ls -laZ /dev/socket/pacm/ 2>/dev/null"))
    report.append("")

    # meta-atci
    report.append("─── META-ATCI Socket ───")
    report.append(adb_root("ls -laZ /dev/socket/meta-atci 2>/dev/null"))
    report.append("")

    # modem devices
    report.append("─── Modem Device Nodes ───")
    report.append(adb_root("ls -laZ /dev/ttyC* /dev/ttyGS* /dev/umts* 2>/dev/null"))
    report.append("")

    # ttyGS0 context (COM6 on PC)
    report.append("─── ttyGS0 = COM6 on PC ───")
    report.append(adb_root("ls -laZ /dev/ttyGS0 2>/dev/null"))
    report.append("Note: ttyGS0 routes through at_distributor -> PACM filter -> modem")
    report.append("      PACM blocks unregistered AP-side commands from this path")
    report.append("")

    # ttyC_AT context
    report.append("─── ttyC_AT = Direct Modem HW Port ───")
    report.append(adb_root("ls -laZ /dev/ttyC_AT 2>/dev/null"))
    report.append("Note: ttyC_AT is the raw hardware UART to Shannon CP (modem)")
    report.append("      Can be used directly from root to bypass PACM")
    report.append("")

    # at_distributor
    report.append("─── at_distributor Binary ───")
    report.append(adb_root("ls -la /system/bin/at_distributor 2>/dev/null"))
    at_cmds = adb_root("strings /system/bin/at_distributor | grep '^AT' | sort | uniq")
    report.append("AT commands registered in at_distributor whitelist:")
    report.append(at_cmds)
    report.append("")

    # RIL processes
    report.append("─── Radio/Modem Processes ───")
    report.append(adb_root("ps -A | grep -E 'rild|at_dist|radio|modem'"))
    report.append("")

    # PACM error explanation
    report.append("─── Why Commands Are Blocked ───")
    report.append("+CME Error:PACM(AP),UNREGISTED means:")
    report.append("  • Command sent via COM6 (ttyGS0) goes to at_distributor")
    report.append("  • at_distributor checks command against PACM whitelist")
    report.append("  • PACM socket (/dev/socket/pacm/pacmservice) filters it")
    report.append("  • If command not in whitelist: PACM(AP),UNREGISTED returned")
    report.append("")
    report.append("+CME Error:PACM(AP),MULTIPLE_CMD means:")
    report.append("  • Multiple AT commands sent in one line (e.g. 'AT+A? AT+B?')")
    report.append("  • PACM/at_distributor does not allow concatenated commands")
    report.append("  • Send one command at a time to avoid this")
    report.append("")

    # Fix recommendations
    report.append("─── BYPASS OPTIONS (Root Required) ───")
    report.append("1. meta-atci socket: /dev/socket/meta-atci")
    report.append("   Used by Samsung diag tools - direct modem access, no PACM")
    report.append("")
    report.append("2. ttyC_AT direct write (needs SELinux permissive or context change):")
    report.append("   echo -e 'AT+CLAC\\r\\n' > /dev/ttyC_AT")
    report.append("")
    report.append("3. Stop at_distributor, write directly to ttyGS0:")
    report.append("   setprop ctl.stop at_distributor")
    report.append("   echo -e 'AT+CLAC\\r\\n' > /dev/ttyGS0  (from device side)")
    report.append("   setprop ctl.start at_distributor")
    report.append("")
    report.append("4. Use RILD socket (for network commands):")
    report.append("   rild communicates via /dev/umts_ipc0 (Samsung IPC protocol)")
    report.append("   Not AT-based, uses Samsung-proprietary IPC format")

    return "\n".join(report)


def test_bypass_methods(cmd="+CSQ"):
    """Test all bypass methods with a simple command."""
    results = {}

    results["Method: meta-atci socket"] = send_at_via_meta_atci(cmd)
    results["Method: ttyC_AT direct"] = send_at_via_ttyC_AT(cmd)
    results["Method: umts_router"] = send_at_via_umts_router(cmd)

    return results


def probe_all_commands_via_meta(commands):
    """Send a list of AT commands via meta-atci and return results."""
    results = {}
    for cmd in commands:
        method, response = send_at_best_effort(cmd)
        results[cmd] = {"method": method, "response": response}
        time.sleep(0.2)
    return results


def stop_at_distributor():
    """Stop at_distributor to allow direct COM port access without PACM."""
    result = adb_root("setprop ctl.stop at_distributor && sleep 1 && ps -A | grep at_dist | wc -l")
    return result


def start_at_distributor():
    """Restart at_distributor."""
    result = adb_root("setprop ctl.start at_distributor && sleep 1 && ps -A | grep at_dist | wc -l")
    return result


def get_at_distributor_status():
    return adb_root("ps -A | grep at_distributor")


if __name__ == "__main__":
    print("Galaxy AT Root Investigator")
    print("="*50)

    connected, devices = check_adb_connected()
    if not connected:
        print("ERROR: No ADB device connected!")
        print(f"Run: {ADB_PATH} devices")
        sys.exit(1)

    print(f"Device: {devices[0]}")
    print()

    if "--investigate" in sys.argv or len(sys.argv) == 1:
        print(investigate_pacm())

    if "--test-bypass" in sys.argv:
        print("\nTesting bypass methods with AT+CSQ...")
        results = test_bypass_methods("+CSQ")
        for k, v in results.items():
            print(f"\n{k}:\n{v}")

    if "--probe" in sys.argv:
        cmds = ["+CLAC", "+CAVIMS?", "+IMS?", "+VOLTE?", "+EIMS?", "+CREG?", "+CEREG?", "+CSQ", "+DEVCONINFO"]
        print("\nProbing blocked commands via bypass methods...")
        results = probe_all_commands_via_meta(cmds)
        for cmd, data in results.items():
            print(f"\nAT{cmd} [{data['method']}]:\n{data['response']}")
