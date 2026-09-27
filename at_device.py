#!/usr/bin/env python3
"""
On-device AT command sender via /dev/ttyC_AT
Runs on the Android device itself (via ADB shell)
Bypasses PACM completely by talking to the raw hardware modem port.

Usage: adb shell su 0 python3 /data/local/tmp/at_device.py +CSQ
       adb shell su 0 python3 /data/local/tmp/at_device.py +CLAC
       adb shell su 0 python3 /data/local/tmp/at_device.py --probe
"""
import sys
import os
import time
import termios
import struct

TTYC_AT = "/dev/ttyC_AT"
BAUD = 115200

def setup_tty(fd):
    """Configure raw serial mode for ttyC_AT."""
    iflag, oflag, cflag, lflag, ispeed, ospeed, cc = termios.tcgetattr(fd)
    # Raw mode
    lflag &= ~(termios.ECHO | termios.ICANON | termios.ISIG | termios.IEXTEN)
    iflag &= ~(termios.IXON | termios.IXOFF | termios.ICRNL | termios.INLCR)
    oflag &= ~termios.OPOST
    cflag |= termios.CLOCAL | termios.CREAD
    # 8N1
    cflag &= ~termios.CSIZE
    cflag |= termios.CS8
    cflag &= ~termios.PARENB
    cflag &= ~termios.CSTOPB
    # Set baud - use B115200
    termios.tcsetattr(fd, termios.TCSANOW, [iflag, oflag, cflag, lflag, ispeed, ospeed, cc])


def send_at(cmd, timeout=3.0):
    """Send AT command to ttyC_AT and read response."""
    at_str = f"AT{cmd}\r\n".encode("ascii")
    
    try:
        fd = os.open(TTYC_AT, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    except PermissionError as e:
        return f"Permission denied on {TTYC_AT}: {e}\nTry: setenforce 0 or run as radio context"
    except Exception as e:
        return f"Cannot open {TTYC_AT}: {e}"

    try:
        os.write(fd, at_str)
        time.sleep(0.1)
        
        response = b""
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                chunk = os.read(fd, 1024)
                if chunk:
                    response += chunk
                    if b"OK" in response or b"ERROR" in response:
                        break
            except BlockingIOError:
                time.sleep(0.05)
        
        return response.decode("utf-8", errors="replace").strip()
    except Exception as e:
        return f"Error: {e}"
    finally:
        os.close(fd)


PROBE_COMMANDS = [
    ("AT Ping", ""),
    ("Verbose Errors", "+CMEE=2"),
    ("List All Commands", "+CLAC"),
    ("Signal Quality", "+CSQ"),
    ("Operator", "+COPS?"),
    ("Network Reg.", "+CREG?"),
    ("EPS Reg.", "+CEREG?"),
    ("GPRS Reg.", "+CGREG?"),
    ("IMSI", "+CIMI"),
    ("IMEI", "+GSN"),
    ("Battery", "+CBC"),
    ("SMSC", "+CSCA?"),
    ("IMS Status", "+IMS?"),
    ("VoLTE Status", "+VOLTE?"),
    ("EIMS", "+EIMS?"),
    ("CAVIMS", "+CAVIMS?"),
    ("ECAVIMS", "+ECAVIMS?"),
    ("DevConInfo", "+DEVCONINFO"),
    ("IMS Config", "*MIMSCFG?"),
    ("Clock", "+CCLK?"),
    ("Forward Status", "+CCFC=4,2"),
    ("Call Waiting", "+CCWA?"),
    ("CLIP", "+CLIP?"),
    ("CLIR", "+CLIR?"),
]


if __name__ == "__main__":
    print(f"Galaxy AT ttyC_AT Direct Access")
    print(f"Device: ttyC_AT = {TTYC_AT}")
    print(f"UID: {os.getuid()}")
    print("=" * 50)

    if len(sys.argv) > 1 and sys.argv[1] == "--probe":
        print("Probing all commands via ttyC_AT (bypasses PACM)...")
        print()
        for name, cmd in PROBE_COMMANDS:
            print(f"[{name}] AT{cmd}")
            result = send_at(cmd, timeout=4.0)
            print(f"  => {result}")
            print()
            time.sleep(0.3)
    elif len(sys.argv) > 1:
        cmd = sys.argv[1]
        result = send_at(cmd)
        print(f"AT{cmd} => {result}")
    else:
        # Default: ping
        print(send_at("", timeout=2))
