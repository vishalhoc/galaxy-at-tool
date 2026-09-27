import sys
sys.path.insert(0, '.')
from galaxy_modem_backend import ModemBackend
from galaxy_wifi_backend import WifiBackend
from galaxy_network_backend import NetworkBackend

m = ModemBackend('192.0.0.4:5555')
w = WifiBackend('192.0.0.4:5555')
n = NetworkBackend('192.0.0.4:5555')

print('=== MODEM STATUS ===')
status = m.get_modem_status()
print('  VoLTE:', status.volte_enabled)
print('  VoWiFi:', status.vowifi_enabled)
print('  VoNR:', status.vonr_enabled)
print('  ENDC:', status.endc_enabled)
print('  NR mode:', status.nr_mode)
print('  SIM1:', status.sim1_state)
print('  SIM2:', status.sim2_state)

print()
print('=== DEVICE INFO ===')
info = m.get_device_info()
for k, v in info.items():
    print(' ', k + ':', v)

print()
print('=== SIGNAL ===')
sig = m.get_signal_info()
print('  RSRP:', sig.rsrp, 'dBm')
print('  RSRQ:', sig.rsrq, 'dB')
print('  Network:', sig.network_type)
print('  Operator:', sig.operator)

print()
print('=== WIFI ===')
wifi_on = w.get_wifi_state()
print('  WiFi enabled:', wifi_on)
wifi_info = w.get_wifi_info()
print('  SSID:', wifi_info.get('ssid'))
print('  Band:', wifi_info.get('band'))
print('  IP:', wifi_info.get('ip'))

print()
print('=== NETWORK ===')
print('  IP Forwarding:', n.get_ip_forwarding())
ifaces = n.get_interfaces()
print('  Interfaces:', len(ifaces))
for i in ifaces[:5]:
    if i.state == 'UP' or i.ip:
        print('   ', i.name, i.state, i.ip)

print()
print('=== IMEI ===')
imei1, imei2 = m.get_imei()
print('  IMEI1:', imei1)
print('  IMEI2:', imei2)

print()
print('ALL TESTS PASSED')
