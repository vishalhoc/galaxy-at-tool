import subprocess
import time
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class WifiNetwork:
    ssid: str
    bssid: str
    signal: int
    frequency: int
    security: str
    connected: bool

@dataclass
class HotspotConfig:
    ssid: str
    password: str
    security: str
    band: int
    channel: int
    max_clients: int
    hidden: bool
    enabled: bool

@dataclass
class HotspotClient:
    ip: str
    mac: str
    hostname: str
    connected_time: str

class WifiBackend:
    def __init__(self, device_serial: str):
        self.device_serial = device_serial
        self.adb_path = r"C:\Users\visha\AppData\Local\Android\Sdk\platform-tools\adb.exe"

    def _adb(self, cmd: str, root: bool = False, timeout: int = 15) -> tuple[str, str, int]:
        adb_cmd = [self.adb_path, "-s", self.device_serial, "shell"]
        if root:
            adb_cmd += ["su", "-c", cmd]
        else:
            adb_cmd.append(cmd)

        try:
            result = subprocess.run(adb_cmd, capture_output=True, text=True, timeout=timeout)
            return result.stdout.strip(), result.stderr.strip(), result.returncode
        except subprocess.TimeoutExpired:
            return "", "Timeout", -1
        except Exception as e:
            return "", str(e), -1

    def get_wifi_state(self) -> bool:
        out, _, _ = self._adb("settings get global wifi_on")
        return out.strip() == '1'

    def set_wifi(self, enabled: bool) -> bool:
        cmd = "enable" if enabled else "disable"
        _, _, rc = self._adb(f"svc wifi {cmd}", root=True)
        return rc == 0

    def get_wifi_info(self) -> dict:
        import re
        info = {
            'ssid': 'Not connected', 'bssid': '', 'rssi': 0,
            'frequency': 0, 'link_speed': 0, 'band': 'Unknown', 'ip': ''
        }
        # Parse dumpsys wifi for connection info
        out, _, _ = self._adb("dumpsys wifi 2>/dev/null | grep -E 'mWifiInfo|SSID:|BSSID:|rssi:|freq:|linkSpeed:' | head -20")
        ssid_m = re.search(r'SSID:\s*"?([^",\n]+)"?', out)
        bssid_m = re.search(r'BSSID:\s*([0-9a-f:]{17})', out, re.I)
        rssi_m = re.search(r'rssi:\s*(-?\d+)', out)
        freq_m = re.search(r'freq(?:uency)?:\s*(\d+)', out)
        speed_m = re.search(r'linkSpeed:\s*(\d+)', out)

        if ssid_m: info['ssid'] = ssid_m.group(1).strip()
        if bssid_m: info['bssid'] = bssid_m.group(1)
        if rssi_m: info['rssi'] = int(rssi_m.group(1))
        if freq_m:
            info['frequency'] = int(freq_m.group(1))
            info['band'] = '5GHz' if info['frequency'] > 4000 else '2.4GHz'
        if speed_m: info['link_speed'] = int(speed_m.group(1))

        # Get IP from ip addr show wlan0 - extract only inet line
        ip_out, _, _ = self._adb("ip addr show wlan0 2>/dev/null | grep 'inet ' | head -1")
        ip_m = re.search(r'inet\s+([\d.]+)/', ip_out)
        if ip_m: info['ip'] = ip_m.group(1)

        return info

    def scan_networks(self) -> List[WifiNetwork]:
        import re
        self._adb("cmd wifi start-scan")
        time.sleep(3)
        out, _, _ = self._adb("cmd wifi list-scan-results 2>/dev/null")
        networks = []
        for line in out.split('\n'):
            line = line.strip()
            if not line or line.startswith('SSID') or line.startswith('---'): continue
            # Try to parse scan result line
            m = re.match(r'(.+?)\s+([\d.]+)\s+(-?\d+)\s+(.*)', line)
            if m:
                net = WifiNetwork(
                    ssid=m.group(1).strip(),
                    bssid='',
                    frequency=int(float(m.group(2))) if m.group(2) else 0,
                    signal=int(m.group(3)) if m.group(3) else 0,
                    security=m.group(4).strip() if m.group(4) else '',
                    connected=False
                )
                if net.ssid:
                    networks.append(net)
        return networks

    def get_saved_networks(self) -> List[str]:
        out, _, _ = self._adb("cmd wifi list-networks 2>/dev/null")
        networks = []
        for line in out.splitlines():
            line = line.strip()
            if line and not line.startswith('Network') and not line.startswith('---'):
                parts = line.split()
                if len(parts) >= 2:
                    networks.append(' '.join(parts[1:]))
                elif parts:
                    networks.append(parts[0])
        return networks

    def get_hotspot_config(self) -> HotspotConfig:
        import re
        cfg = HotspotConfig('Galaxy_Hotspot', '', 'WPA2', 0, 0, 10, False, False)
        out, _, _ = self._adb("dumpsys wifi 2>/dev/null | grep -A 20 'rec.*SET_AP\\|SoftApModeConfiguration\\|ssid =\\|Passphrase\\|MaxClient\\|SecurityType\\|HiddenSsid' | head -30")
        ssid_m = re.search(r'ssid\s*=\s*"([^"]*)"', out)
        if ssid_m: cfg.ssid = ssid_m.group(1)
        maxc_m = re.search(r'MaxClient\s*=\s*(\d+)', out)
        if maxc_m: cfg.max_clients = int(maxc_m.group(1))
        hidden_m = re.search(r'HiddenSsid\s*=\s*(\w+)', out)
        if hidden_m: cfg.hidden = hidden_m.group(1).lower() == 'true'
        # Check if softap is running
        state_out, _, _ = self._adb("dumpsys wifi 2>/dev/null | grep -c 'SoftApModeManager'")
        cfg.enabled = state_out.strip() != '0'
        return cfg

    def set_hotspot(self, enabled: bool) -> bool:
        cmd = "start-softap" if enabled else "stop-softap"
        _, _, rc = self._adb(f"cmd wifi {cmd}", root=True)
        return rc == 0

    def set_hotspot_ssid(self, ssid: str) -> bool:
        _, _, rc = self._adb(f"settings put global wifi_ap_ssid {ssid}", root=True)
        return rc == 0

    def set_hotspot_password(self, password: str) -> bool:
        _, _, rc = self._adb(f"settings put global wifi_ap_passwd {password}", root=True)
        return rc == 0

    def set_hotspot_band(self, band: int) -> bool:
        _, _, rc = self._adb(f"settings put global wifi_ap_band {band}", root=True)
        return rc == 0

    def set_hotspot_channel(self, channel: int) -> bool:
        _, _, rc = self._adb(f"settings put global wifi_ap_channel {channel}", root=True)
        return rc == 0

    def set_max_clients(self, max_clients: int) -> bool:
        _, _, rc = self._adb(f"setprop vendor.wifiap.maxclient {max_clients}", root=True)
        return rc == 0

    def get_hotspot_clients(self) -> List[HotspotClient]:
        out, _, _ = self._adb("ip neigh show dev swlan0", root=True)
        return []

    def block_client(self, mac: str) -> bool:
        _, _, rc1 = self._adb(f"iptables -I FORWARD -m mac --mac-source {mac} -j DROP", root=True)
        _, _, rc2 = self._adb(f"wpa_cli disassociate {mac}", root=True)
        return rc1 == 0

    def unblock_client(self, mac: str) -> bool:
        _, _, rc = self._adb(f"iptables -D FORWARD -m mac -j DROP", root=True)
        return rc == 0

    def get_wifi_ap_state(self) -> str:
        out, _, _ = self._adb("dumpsys wifi | grep SoftApState", root=True)
        return out

    def set_hidden_ssid(self, hidden: bool) -> bool:
        val = "1" if hidden else "0"
        _, _, rc = self._adb(f"settings put global wifi_ap_hidden_ssid {val}", root=True)
        return rc == 0

    def get_wifi_direct_info(self) -> str:
        out, _, _ = self._adb("dumpsys wifip2p | head -n 30", root=True)
        return out

    def set_wifi_country_code(self, cc: str) -> bool:
        _, _, rc = self._adb(f"cmd wifi set-country-code {cc}", root=True)
        return rc == 0

    def get_wifi_stats(self) -> str:
        out, _, _ = self._adb("dumpsys wifi | grep -E 'Tx|Rx|packets|bytes' | head -n 20", root=True)
        return out
