import subprocess
import re
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional

ADB = r'C:\Users\visha\AppData\Local\Android\Sdk\platform-tools\adb.exe'

@dataclass
class InterfaceInfo:
    name: str
    state: str
    ip: str
    mac: str
    rx_bytes: int
    tx_bytes: int
    mtu: int

@dataclass
class FirewallRule:
    chain: str
    proto: str
    src: str
    dst: str
    in_if: str
    out_if: str
    action: str
    comment: str

class NetworkBackend:
    def __init__(self, device_serial: str):
        self.device_serial = device_serial

    def _adb(self, cmd: str, root: bool = False, timeout: int = 15) -> Tuple[str, str, int]:
        adb_cmd = [ADB, '-s', self.device_serial, 'shell']
        if root:
            adb_cmd += ['su', '-c', cmd]
        else:
            adb_cmd.append(cmd)

        try:
            process = subprocess.run(adb_cmd, capture_output=True, text=True, timeout=timeout)
            return process.stdout.strip(), process.stderr.strip(), process.returncode
        except subprocess.TimeoutExpired:
            return "", "Timeout expired", -1
        except Exception as e:
            return "", str(e), -1

    def get_interfaces(self) -> List[InterfaceInfo]:
        stdout, _, _ = self._adb('ip addr show')
        interfaces = []
        current_iface = None
        
        for line in stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            
            # Match interface definition line
            match = re.match(r'^\d+:\s+([^:]+):\s+<([^>]+)>\s+mtu\s+(\d+)', line)
            if match:
                if current_iface:
                    interfaces.append(current_iface)
                
                name = match.group(1).split('@')[0]
                flags = match.group(2)
                mtu = int(match.group(3))
                state = 'UP' if 'UP' in flags else 'DOWN'
                
                current_iface = InterfaceInfo(
                    name=name, state=state, ip='', mac='', 
                    rx_bytes=0, tx_bytes=0, mtu=mtu
                )
                
                # Fetch rx/tx bytes
                rx_out, _, _ = self._adb(f'cat /sys/class/net/{name}/statistics/rx_bytes')
                tx_out, _, _ = self._adb(f'cat /sys/class/net/{name}/statistics/tx_bytes')
                
                if rx_out.isdigit():
                    current_iface.rx_bytes = int(rx_out)
                if tx_out.isdigit():
                    current_iface.tx_bytes = int(tx_out)
                    
            elif current_iface:
                if line.startswith('link/ether') or line.startswith('link/ieee802.11'):
                    parts = line.split()
                    if len(parts) >= 2:
                        current_iface.mac = parts[1]
                elif line.startswith('inet '):
                    parts = line.split()
                    if len(parts) >= 2:
                        current_iface.ip = parts[1]
                        
        if current_iface:
            interfaces.append(current_iface)
            
        return interfaces

    def get_routing_table(self) -> str:
        stdout, _, _ = self._adb('ip route show')
        return stdout

    def get_ip_rules(self) -> str:
        stdout, _, _ = self._adb('ip rule list')
        return stdout

    def get_dns_servers(self) -> List[str]:
        dns1, _, _ = self._adb('getprop net.dns1')
        dns2, _, _ = self._adb('getprop net.dns2')
        servers = []
        if dns1: servers.append(dns1)
        if dns2: servers.append(dns2)
        return servers

    def set_dns(self, dns1: str, dns2: str = '') -> bool:
        _, _, rc1 = self._adb(f'setprop net.dns1 {dns1}', root=True)
        rc2 = 0
        if dns2:
            _, _, rc2 = self._adb(f'setprop net.dns2 {dns2}', root=True)
        return rc1 == 0 and rc2 == 0

    def get_tethering_status(self) -> Dict[str, bool]:
        tether_out, _, _ = self._adb('dumpsys tethering')
        status = {
            'usb': False,
            'wifi': False,
            'bluetooth': False,
            'ethernet': False
        }
        
        # Parse active tethering interfaces
        if 'rndis0' in tether_out or 'usb0' in tether_out:
            status['usb'] = True
        if 'swlan0' in tether_out or 'wlan0' in tether_out:
            status['wifi'] = True
        if 'bt-pan' in tether_out:
            status['bluetooth'] = True
        if 'eth0' in tether_out:
            status['ethernet'] = True
            
        return status

    def set_usb_tethering(self, enabled: bool) -> bool:
        val = 1 if enabled else 0
        _, _, rc = self._adb(f'service call connectivity 30 i32 1 i32 {val}', root=True)
        return rc == 0

    def set_ethernet_tethering(self, enabled: bool) -> bool:
        if enabled:
            self._adb('ip link set eth0 up', root=True)
            self._adb('ndc tether interface add eth0', root=True)
            _, _, rc = self._adb('ndc tether start', root=True)
            return rc == 0
        else:
            self._adb('ndc tether interface remove eth0', root=True)
            # Do not stop completely in case others are tethering
            return True

    def set_bluetooth_tethering(self, enabled: bool) -> bool:
        val = 1 if enabled else 0
        _, _, rc = self._adb(f'service call connectivity 30 i32 2 i32 {val}', root=True)
        return rc == 0

    def get_iptables_rules(self, table: str = 'filter') -> str:
        stdout, _, _ = self._adb(f'iptables -t {table} -L -v -n --line-numbers', root=True)
        return stdout

    def add_firewall_rule(self, rule: FirewallRule) -> bool:
        cmd = f'iptables -A {rule.chain}'
        if rule.proto: cmd += f' -p {rule.proto}'
        if rule.src: cmd += f' -s {rule.src}'
        if rule.dst: cmd += f' -d {rule.dst}'
        if rule.in_if: cmd += f' -i {rule.in_if}'
        if rule.out_if: cmd += f' -o {rule.out_if}'
        if rule.action: cmd += f' -j {rule.action}'
        if rule.comment: cmd += f' -m comment --comment "{rule.comment}"'
        
        _, _, rc = self._adb(cmd, root=True)
        return rc == 0

    def delete_firewall_rule(self, chain: str, rule_num: int) -> bool:
        _, _, rc = self._adb(f'iptables -D {chain} {rule_num}', root=True)
        return rc == 0

    def flush_chain(self, chain: str, table: str = 'filter') -> bool:
        _, _, rc = self._adb(f'iptables -t {table} -F {chain}', root=True)
        return rc == 0

    def setup_nat(self, in_iface: str, out_iface: str) -> bool:
        self.set_ip_forwarding(True)
        # MASQUERADE
        self._adb(f'iptables -t nat -A POSTROUTING -o {out_iface} -j MASQUERADE', root=True)
        # FORWARD
        self._adb(f'iptables -A FORWARD -i {in_iface} -o {out_iface} -j ACCEPT', root=True)
        self._adb(f'iptables -A FORWARD -i {out_iface} -o {in_iface} -m state --state RELATED,ESTABLISHED -j ACCEPT', root=True)
        # Routing rule
        _, _, rc = self._adb(f'ip rule add iif {in_iface} lookup {out_iface}', root=True)
        return True

    def get_nat_table(self) -> str:
        stdout, _, _ = self._adb('iptables -t nat -L -v -n', root=True)
        return stdout

    def set_ip_forwarding(self, enabled: bool) -> bool:
        val = '1' if enabled else '0'
        _, _, rc1 = self._adb(f'echo {val} > /proc/sys/net/ipv4/ip_forward', root=True)
        return rc1 == 0

    def get_ip_forwarding(self) -> bool:
        stdout, _, _ = self._adb('cat /proc/sys/net/ipv4/ip_forward')
        return stdout.strip() == '1'

    def block_ip(self, ip: str) -> bool:
        rc1 = self._adb(f'iptables -I INPUT -s {ip} -j DROP', root=True)[2]
        rc2 = self._adb(f'iptables -I OUTPUT -d {ip} -j DROP', root=True)[2]
        return rc1 == 0 and rc2 == 0

    def unblock_ip(self, ip: str) -> bool:
        rc1 = self._adb(f'iptables -D INPUT -s {ip} -j DROP', root=True)[2]
        rc2 = self._adb(f'iptables -D OUTPUT -d {ip} -j DROP', root=True)[2]
        return rc1 == 0 and rc2 == 0

    def get_connection_stats(self) -> str:
        stdout_tcp, _, _ = self._adb('head -n 20 /proc/net/tcp')
        stdout_tcp6, _, _ = self._adb('head -n 20 /proc/net/tcp6')
        return f"TCP IPv4:\n{stdout_tcp}\n\nTCP IPv6:\n{stdout_tcp6}"

    def get_bandwidth_usage(self) -> str:
        stdout, _, _ = self._adb('cat /proc/net/dev')
        result = []
        for line in stdout.splitlines()[2:]:
            parts = line.split(':')
            if len(parts) == 2:
                iface = parts[0].strip()
                stats = parts[1].split()
                if len(stats) >= 9:
                    rx_bytes = int(stats[0])
                    tx_bytes = int(stats[8])
                    if rx_bytes > 0 or tx_bytes > 0:
                        result.append(f"{iface}: RX: {rx_bytes / (1024*1024):.2f} MB | TX: {tx_bytes / (1024*1024):.2f} MB")
        return "\n".join(result)

    def ping(self, host: str, count: int = 4) -> str:
        stdout, _, _ = self._adb(f'ping -c {count} {host}', timeout=30)
        return stdout

    def traceroute(self, host: str) -> str:
        stdout, _, _ = self._adb(f'traceroute -n -m 15 {host}', timeout=60)
        return stdout

    def get_ndc_status(self) -> str:
        stdout, _, _ = self._adb('ndc status', root=True)
        return stdout

    def run_custom_iptables(self, cmd: str) -> str:
        stdout, stderr, _ = self._adb(f'iptables {cmd} 2>&1', root=True)
        return stdout if stdout else stderr

    def run_ip_command(self, cmd: str) -> str:
        stdout, stderr, _ = self._adb(f'ip {cmd} 2>&1', root=True)
        return stdout if stdout else stderr
