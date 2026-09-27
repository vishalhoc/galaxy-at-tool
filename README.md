# Galaxy AT Tool & Network Master

[![Platform](https://img.shields.io/badge/Platform-Windows%20|%20Linux%20|%20Android-blue.svg)](https://python.org)
[![Python](https://img.shields.io/badge/Python-3.8+-brightgreen.svg)](https://python.org)
[![Target](https://img.shields.io/badge/Device-Samsung%20Galaxy%20M32%205G-orange.svg)](https://www.samsung.com)

A comprehensive Python-based desktop application and root command suite for Samsung Galaxy Android devices. Features an intuitive graphical interface (GUI) and CLI for sending low-level **Hayes AT commands** directly to the baseband modem, bypassing Samsung RIL restrictions, controlling mobile network bands, automating Wi-Fi / AP settings, and monitoring live telemetry.

---

## 🌟 Features

### 📡 Galaxy AT Command Engine
- **Direct Baseband Communication**: Connects to `/dev/ttyC_AT` (MediaTek), `/dev/umts_at0`, or USB Samsung Modem COM ports.
- **RIL Bypass**: Utilizes root namespace injection (`nsenter`) to communicate with the modem even when Samsung's RIL daemon holds exclusive locks.
- **Interactive GUI**:
  - Live serial response viewer with syntax highlighting.
  - Preset library of diagnostic commands (Signal Quality `+CSQ`, Network Registration `+CREG`, Radio Access Technology `+COPS`, SIM IMSI/ICCID, NVRAM parameters).
  - Custom command sender with timeout controls.

### 🌐 Network Master Suite
- **Radio & Band Control**: Inspect and configure 5G NR SA/NSA, LTE CA, and VoNR status.
- **Interface Manager**: Real-time traffic monitoring across `rmnet_data*`, `ccmni*`, `wlan0`, and `eth0`.
- **Wi-Fi & Hotspot Automation**: Remote hotspot management and dual virtual AP control.
- **Wireless ADB Helper**: One-click pairing and persistent Wi-Fi ADB connection tool.

---

## 📁 Repository Structure

```text
├── galaxy_at_gui.py          # Tkinter desktop graphical interface
├── galaxy_at_tool.py         # Standalone CLI AT command terminal
├── galaxy_at_root.py         # On-device root AT command proxy
├── galaxy_network_master.py  # Network Master comprehensive dashboard
├── galaxy_modem_backend.py   # Modem telemetry and band control backend
├── galaxy_network_backend.py # Linux routing table & iptables backend
├── galaxy_wifi_backend.py    # Wi-Fi STA and AP manager backend
├── at_device.py              # ADB device discovery and transport
├── at_shell.sh               # Root helper script for Android shell
├── Launch_Galaxy_AT_Tool.bat # Windows double-click launcher
├── Launch_Network_Master.bat # Windows double-click launcher for Network Master
├── Connect_WiFi_ADB.bat      # Quick wireless ADB connector
└── Galaxy_AT_Tool.vbs        # Silent background launcher
```

---

## 🚀 Quick Start

### Prerequisites
- Windows 10/11 or Linux
- Python 3.8 or newer
- Android device with USB Debugging enabled (and root access for `/dev/ttyC_AT` direct mode)
- Android Platform Tools (`adb`) in system PATH

### Installation & Run

1. Clone this repository:
   ```bash
   git clone https://github.com/vishalhoc/galaxy-at-tool.git
   cd galaxy-at-tool
   ```

2. Run the Graphical Interface:
   - On Windows: Double-click `Launch_Galaxy_AT_Tool.bat` or run:
     ```bash
     python galaxy_at_gui.py
     ```
   - On Linux:
     ```bash
     python3 galaxy_at_gui.py
     ```

3. CLI Mode:
   ```bash
   python galaxy_at_tool.py --command "AT+CSQ"
   python galaxy_at_tool.py --interactive
   ```

---

## 🛠️ Supported AT Commands Reference

| Command | Description |
|---|---|
| `AT` | Attention / Ping modem |
| `ATI` | Display modem manufacturer and firmware info |
| `AT+CSQ` | Query Received Signal Strength Indication (RSSI) |
| `AT+CREG?` | Query Circuit Switched network registration |
| `AT+CEREG?` | Query EPS / LTE network registration status |
| `AT+COPS?` | Current network operator name and technology |
| `AT+CGDCONT?` | Query active PDP context APN profiles |
| `AT+CGSN` | Query IMEI / Serial number |

---

## 📜 License
Distributed under the MIT License. See `LICENSE` for details.
