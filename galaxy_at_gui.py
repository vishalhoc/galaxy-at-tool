"""
Galaxy AT Tool - PyQt6 GUI
Modern desktop application for Samsung Galaxy AT command interface.
Supports: Samsung Galaxy M32 5G and other Samsung devices.
"""
import sys
import subprocess
import threading
import shutil
import os
from time import sleep

import serial
import serial.tools.list_ports

from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QSize
)
from PyQt6.QtGui import (
    QFont, QIcon, QColor, QPalette, QTextCursor, QAction
)
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QComboBox, QTextEdit, QTabWidget,
    QLineEdit, QStatusBar, QGroupBox, QSplitter, QTableWidget,
    QTableWidgetItem, QHeaderView, QProgressBar, QFrame,
    QMessageBox, QToolBar, QSizePolicy, QScrollArea, QGridLayout
)

# ─────────────────────────── Dark Theme Stylesheet ───────────────────────────
DARK_STYLE = """
QMainWindow, QWidget {
    background-color: #1a1a2e;
    color: #e0e0e0;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}
QTabWidget::pane {
    border: 1px solid #2d2d5e;
    background-color: #16213e;
    border-radius: 4px;
}
QTabBar::tab {
    background-color: #0f3460;
    color: #a0a0c0;
    padding: 8px 18px;
    border-radius: 4px 4px 0 0;
    margin-right: 2px;
    font-weight: bold;
}
QTabBar::tab:selected {
    background-color: #e94560;
    color: #ffffff;
}
QTabBar::tab:hover:!selected {
    background-color: #1a1a5e;
    color: #ffffff;
}
QPushButton {
    background-color: #0f3460;
    color: #e0e0e0;
    border: 1px solid #2d2d5e;
    border-radius: 6px;
    padding: 7px 16px;
    font-weight: bold;
    min-width: 80px;
}
QPushButton:hover {
    background-color: #1a4a8a;
    border-color: #4a6fa5;
}
QPushButton:pressed {
    background-color: #e94560;
}
QPushButton:disabled {
    background-color: #2a2a4e;
    color: #555577;
    border-color: #333355;
}
QPushButton#connectBtn {
    background-color: #1a6e3c;
    border-color: #2d8a50;
    min-width: 110px;
    padding: 8px 16px;
}
QPushButton#connectBtn:hover {
    background-color: #2a8e4c;
}
QPushButton#disconnectBtn {
    background-color: #8e1a1a;
    border-color: #aa2d2d;
    min-width: 110px;
    padding: 8px 16px;
}
QPushButton#disconnectBtn:hover {
    background-color: #aa2a2a;
}
QPushButton#refreshBtn {
    background-color: #4a3a80;
    border-color: #6a5aaa;
}
QPushButton#sendBtn {
    background-color: #e94560;
    border-color: #ff6080;
    min-width: 70px;
}
QPushButton#sendBtn:hover {
    background-color: #ff5570;
}
QComboBox {
    background-color: #0f3460;
    color: #e0e0e0;
    border: 1px solid #2d2d5e;
    border-radius: 5px;
    padding: 5px 10px;
    min-width: 120px;
}
QComboBox::drop-down {
    border: none;
    padding-right: 8px;
}
QComboBox QAbstractItemView {
    background-color: #16213e;
    color: #e0e0e0;
    border: 1px solid #2d2d5e;
    selection-background-color: #e94560;
}
QTextEdit, QLineEdit {
    background-color: #0d1b2a;
    color: #00ff88;
    border: 1px solid #1e3a5f;
    border-radius: 5px;
    padding: 6px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
}
QLineEdit {
    color: #e0e0e0;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #2d2d5e;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 8px;
    font-weight: bold;
    color: #a0c4ff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 6px;
    left: 12px;
}
QTableWidget {
    background-color: #0d1b2a;
    color: #e0e0e0;
    border: 1px solid #1e3a5f;
    gridline-color: #1e3a5f;
    border-radius: 4px;
}
QTableWidget::item {
    padding: 5px;
}
QTableWidget::item:selected {
    background-color: #e94560;
    color: #ffffff;
}
QHeaderView::section {
    background-color: #0f3460;
    color: #a0c4ff;
    padding: 6px 10px;
    border: none;
    font-weight: bold;
    border-right: 1px solid #2d2d5e;
}
QStatusBar {
    background-color: #0f3460;
    color: #a0c4ff;
    border-top: 1px solid #2d2d5e;
    padding: 3px;
}
QProgressBar {
    background-color: #1a1a2e;
    border: 1px solid #2d2d5e;
    border-radius: 4px;
    text-align: center;
    color: white;
}
QProgressBar::chunk {
    background-color: #e94560;
    border-radius: 3px;
}
QScrollBar:vertical {
    background-color: #1a1a2e;
    width: 10px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background-color: #2d2d5e;
    border-radius: 5px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background-color: #4a4a7e;
}
QToolBar {
    background-color: #0f3460;
    border-bottom: 1px solid #2d2d5e;
    padding: 4px;
    spacing: 6px;
}
QToolBar::separator {
    background-color: #2d2d5e;
    width: 1px;
    margin: 4px 6px;
}
QLabel#deviceLabel {
    color: #00ff88;
    font-weight: bold;
    font-size: 14px;
}
QLabel#portLabel {
    color: #a0c4ff;
}
QFrame#devicePanel {
    background-color: #0d1b2a;
    border: 1px solid #2d2d5e;
    border-radius: 8px;
    padding: 8px;
}
QFrame#statusIndicator {
    border-radius: 7px;
    min-width: 14px;
    max-width: 14px;
    min-height: 14px;
    max-height: 14px;
}
"""

# ─────────────────────────── AT Core Functions ───────────────────────────────
EF_DICT = {
    "IMSI": [0x6f07, {"length": [1, 1], "IMSI": [2, 9]}],
    "GSM Ciphering key Kc": [0x6f20, {"Kc": [1, 8], "sequence number": [9, 9]}],
    "Ciphering and Integrity keys": [0x6f08, {"KSI": [1, 1], "CK": [2, 17], "IK": [18, 33]}],
    "Ciphering and Integrity Keys PS domain": [0x6f09, {"KSIPS": [1, 1], "CKPS": [2, 17], "IKPS": [18, 33]}],
    "TMSI, LAI, RFU and LUS": [0x6f7e, {"TMSI": [1, 4], "LAI": [5, 9], "RFU": [10, 10], "LUS": [11, 11]}],
    "KcGPRS": [0x6f52, {"KcGPRS": [1, 8], "sequence number": [9, 9]}],
    "PTMSI, RAI and RAUS": [0x6f73, {"PTMSI": [1, 4], "PTMSI signature": [5, 7],
                                      "Routing Area Information": [8, 13],
                                      "Routing Area Update Status": [14, 14]}],
}

RSM_TEMPLATE = "+CRSM=176,{},0,0,0"
PB_READ = "+CPBR=1,250"
DEVINFO = "+DEVCONINFO"
VERBOSE_ERROR = "+CMEE=2"
GET_SMSC = "+CSCA?"
GET_IMSI = "+CIMI?"
GET_FWD_CONF = "+CCFC=4,2"
DOWNLOAD_MODE = "+FUS?"
GET_SIGNAL = "+CSQ"
GET_OPERATOR = "+COPS?"
GET_NETWORK_REG = "+CREG?"
GET_MODEL = "+GMM"
GET_REVISION = "+GMR"
GET_SERIAL = "+GSN"
GET_MANUFACTURER = "+CGMI"
GET_BATTERY = "+CBC"


def write_at_cmd(port, cmd, maxlines=5, timeout=0.5):
    """Send AT command and return response string."""
    at_cmdline = "AT{}\r\n".format(cmd)
    with serial.Serial(port, 115200, timeout=timeout) as ser:
        ser.write(at_cmdline.encode("ascii"))
        res = ""
        for _ in range(maxlines):
            try:
                recv = ser.readline().decode("utf-8", errors="replace")
                res += recv
                if "OK" in recv or "ERROR" in recv:
                    break
            except Exception:
                pass
        return res.strip()


def strip_cmd(text):
    return ":".join(text.split(":")[1:])


def send_crsm(port, field):
    res = ""
    attempts = 0
    while "+CRSM" not in res and attempts < 10:
        res = write_at_cmd(port, RSM_TEMPLATE.format(field), timeout=1.0)
        attempts += 1
    if "+CRSM" not in res:
        return "+CRSM: error"
    return [line for line in res.split("\n") if "+CRSM" in line][0]


def ping_at(port):
    """Return True if port responds OK to AT ping."""
    try:
        res = write_at_cmd(port, "", maxlines=3, timeout=1.0)
        return "OK" in res
    except Exception:
        return False


def get_basic_info(port):
    """Query basic device identification AT commands."""
    results = {}
    cmds = {
        "Manufacturer": GET_MANUFACTURER,
        "Model": GET_MODEL,
        "Revision": GET_REVISION,
        "IMEI": GET_SERIAL,
        "Battery": GET_BATTERY,
        "Signal Quality": GET_SIGNAL,
        "Operator": GET_OPERATOR,
        "Network Reg.": GET_NETWORK_REG,
        "IMSI": GET_IMSI,
        "SMSC": GET_SMSC,
    }
    for name, cmd in cmds.items():
        try:
            raw = write_at_cmd(port, cmd, timeout=3)
            # Strip echoed command and OK
            lines = [l.strip() for l in raw.split("\n")
                     if l.strip() and l.strip() != "OK"
                     and not l.strip().startswith("AT")]
            results[name] = "\n".join(lines) if lines else "(empty)"
        except Exception as e:
            results[name] = f"Error: {e}"
    return results


def dump_devconinfo(port):
    """Parse AT+DEVCONINFO response."""
    try:
        devconinfo = write_at_cmd(port, DEVINFO, timeout=8)
        devconinfo = strip_cmd(devconinfo)
        results = {}
        for entry in devconinfo.split(";"):
            entry = entry.strip()
            if not entry or "(" not in entry:
                continue
            parts = entry.split("(", 1)
            name = parts[0].strip()
            val = parts[1].replace(")", "").split("\n")[0].strip()
            if name:
                results[name] = val
        return results
    except Exception as e:
        return {"Error": str(e)}


def dump_phonebook(port):
    """Read SIM phonebook. Returns list of dicts."""
    try:
        pb_str = write_at_cmd(port, PB_READ, maxlines=300, timeout=5)
        entries = []
        for line in pb_str.split("\n"):
            if "+CPBR" not in line:
                continue
            f = strip_cmd(line).split(",")
            f = [s.replace('"', '').strip() for s in f]
            if len(f) < 4:
                continue
            numtype = int(f[2]) if f[2].isdigit() else 0
            type_str = {129: "National", 145: "International", 0: "Null"}.get(numtype, str(numtype))
            entries.append({
                "Index": f[0],
                "Number": f[1],
                "Type": type_str,
                "Name": f[3]
            })
        return entries
    except Exception as e:
        return [{"Index": "Error", "Number": str(e), "Type": "", "Name": ""}]


def dump_iccid(port):
    """Read ICCID from SIM."""
    try:
        raw = send_crsm(port, 0x2fe2)
        iccid = raw.split('"')[1] if '"' in raw else raw
        chunks = [iccid[i:i+2] for i in range(0, len(iccid), 2)]
        raw_fmt = " ".join(chunks)
        decoded = " ".join([c[::-1] for c in chunks])
        return f"Raw:     {raw_fmt}\nDecoded: {decoded}"
    except Exception as e:
        return f"Error reading ICCID: {e}"


def dump_network_info(port):
    """Dump USIM EF files via CRSM. Returns formatted string."""
    lines = []
    for file_name, ident in EF_DICT.items():
        lines.append(f"━━ {file_name} ━━")
        try:
            raw = send_crsm(port, ident[0])
            if '"' not in raw:
                lines.append(f"  (no data: {raw})\n")
                continue
            res = raw.split('"')[1]
            for name, offsets in ident[1].items():
                octets = []
                for byte in range(offsets[0] - 1, offsets[1]):
                    octets.append(res[byte * 2:(byte + 1) * 2])
                line = f"  {name:<32} {' '.join(octets)}"
                if name == "IMSI":
                    try:
                        decoded = (octets[0][1] + " " + octets[0][0] + octets[1][::-1] + " " +
                                   octets[2][::-1] + ''.join([o[::-1] for o in octets[3:]]))
                        line += f"\n    └─ Decoded: {decoded}"
                    except Exception:
                        pass
                if name == "LAI":
                    try:
                        decoded = " ".join([
                            octets[0][::-1] + octets[1][1],
                            octets[2][::-1] + octets[1][0],
                            octets[3][::-1] + octets[4][::-1]
                        ])
                        line += f"\n    └─ Decoded: {decoded}"
                    except Exception:
                        pass
                lines.append(line)
        except Exception as e:
            lines.append(f"  Error: {e}")
        lines.append("")
    return "\n".join(lines)


# ─────────────────────────── ADB Root Helpers ────────────────────────────────

ADB_CANDIDATES = [
    r"C:\SamFwTool\data\adb.exe",
    r"C:\Users\visha\AppData\Local\Android\Sdk\platform-tools\adb.exe",
    r"C:\Xiaomi\XiaomiTool2\res\tools\adb.exe",
    "adb",
]

def find_adb():
    """Find first available adb executable."""
    for candidate in ADB_CANDIDATES:
        if os.path.isfile(candidate):
            return candidate
        if shutil.which(candidate):
            return candidate
    return None


def adb_run(adb_path, args, timeout=15):
    """Run an adb command and return combined stdout+stderr."""
    try:
        result = subprocess.run(
            [adb_path] + args,
            capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace"
        )
        return (result.stdout + result.stderr).strip()
    except subprocess.TimeoutExpired:
        return "(timeout)"
    except Exception as e:
        return f"(error: {e})"


def adb_root_cmd(adb_path, shell_cmd, timeout=15):
    """Run a command on device as root via su 0."""
    return adb_run(adb_path, ["shell", "su", "0", "sh", "-c", shell_cmd], timeout=timeout)


def adb_check_device(adb_path):
    """Check if a device is connected. Returns (bool, serial_id)."""
    out = adb_run(adb_path, ["devices"], timeout=5)
    lines = [l for l in out.split('\n') if '\t' in l and 'offline' not in l]
    if lines:
        return True, lines[0].split('\t')[0]
    return False, None


def adb_send_at_ttycat(adb_path, cmd, timeout=5):
    """Send AT command to ttyC_AT on device (bypasses PACM)."""
    # Use a here-doc style approach: write via tee, read with timeout
    at = f"AT{cmd}\\r\\n"
    shell_cmd = (
        f"chmod 666 /dev/ttyC_AT 2>/dev/null; "
        f"printf '{at}' > /dev/ttyC_AT 2>&1; "
        f"sleep 0.5; "
        f"timeout 2 head -c 4096 /dev/ttyC_AT 2>&1"
    )
    return adb_root_cmd(adb_path, shell_cmd, timeout=timeout + 3)


def adb_send_at_investigation(adb_path):
    """Run full PACM investigation on device."""
    cmds = {
        "Model": "getprop ro.product.model",
        "Android": "getprop ro.build.version.release",
        "Baseband": "getprop gsm.version.baseband",
        "RIL": "getprop gsm.version.ril-impl",
        "Kernel": "uname -r",
        "SELinux": "getenforce",
        "Root": "id",
        "ttyC_AT": "ls -laZ /dev/ttyC_AT 2>/dev/null",
        "ttyGS0 (COM6)": "ls -laZ /dev/ttyGS0 2>/dev/null",
        "meta-atci": "ls -laZ /dev/socket/meta-atci 2>/dev/null",
        "PACM socket": "ls -la /dev/socket/pacm/ 2>/dev/null",
        "at_distributor": "ps -A | grep at_dist",
        "rild": "ps -A | grep rild | head -2",
        "Modem devices": "ls /dev/umts* 2>/dev/null | tr '\\n' ' '",
    }
    results = {}
    for name, cmd in cmds.items():
        results[name] = adb_root_cmd(adb_path, cmd, timeout=8)
    return results


# ─────────────────────────── Root/ADB Tab ────────────────────────────────────

class RootADBTab(QWidget):
    """Root ADB mode tab — PACM bypass via ADB + ttyC_AT."""
    adb_cmd_requested = pyqtSignal(str)  # shell command to run

    def __init__(self):
        super().__init__()
        self.adb_path = None
        self._build_ui()
        self._detect_adb()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Header
        hdr = QHBoxLayout()
        lbl = QLabel("🔓 Root / ADB Mode  —  PACM Bypass")
        lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #ff9944;")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.adb_status_lbl = QLabel("ADB: checking...")
        self.adb_status_lbl.setStyleSheet("color: #ffaa44;")
        hdr.addWidget(self.adb_status_lbl)
        layout.addLayout(hdr)

        # Explanation
        note = QLabel(
            "⚠️  Commands blocked by PACM on COM6 can be sent directly via ADB root → /dev/ttyC_AT\n"
            "This bypasses at_distributor and PACM completely. Device must be rooted (Magisk)."
        )
        note.setStyleSheet("color: #aa8844; font-size: 11px; padding: 4px 0;")
        note.setWordWrap(True)
        layout.addWidget(note)

        # ADB path row
        adb_row = QHBoxLayout()
        adb_row.addWidget(QLabel("ADB Path:"))
        self.adb_path_input = QLineEdit()
        self.adb_path_input.setPlaceholderText("Path to adb.exe (auto-detected)")
        adb_row.addWidget(self.adb_path_input)
        self.adb_detect_btn = QPushButton("🔍 Auto-Detect")
        self.adb_detect_btn.clicked.connect(self._detect_adb)
        adb_row.addWidget(self.adb_detect_btn)
        layout.addLayout(adb_row)

        # Action buttons
        btn_row = QHBoxLayout()
        btns = [
            ("🔍 Investigate PACM", self._run_investigate),
            ("📡 Probe Blocked Cmds", self._run_probe),
            ("🛑 Stop at_distributor", self._stop_atd),
            ("▶ Start at_distributor", self._start_atd),
            ("🗑 Clear", None),
            ("💾 Export", None),
        ]
        self.clear_btn = QPushButton("🗑 Clear")
        self.export_btn = QPushButton("💾 Export")
        for label, fn in btns:
            if label in ("🗑 Clear", "💾 Export"):
                continue
            btn = QPushButton(label)
            btn.setStyleSheet("min-width: 0; padding: 6px 10px; background-color: #3a1a00; border-color: #884400;")
            if fn:
                btn.clicked.connect(fn)
            btn_row.addWidget(btn)
        btn_row.addStretch()
        btn_row.addWidget(self.clear_btn)
        btn_row.addWidget(self.export_btn)
        layout.addLayout(btn_row)

        # ttyC_AT direct AT shell
        tty_grp = QGroupBox("Direct AT via /dev/ttyC_AT (PACM-free)")
        tty_layout = QHBoxLayout(tty_grp)
        at_prefix = QLabel("AT")
        at_prefix.setStyleSheet("color: #ff9944; font-weight: bold; font-size: 14px; font-family: Consolas;")
        tty_layout.addWidget(at_prefix)
        self.tty_cmd_input = QLineEdit()
        self.tty_cmd_input.setPlaceholderText("+CLAC   or   +IMS?   or   +VOLTE?   or   +CREG?  ...")
        self.tty_cmd_input.returnPressed.connect(self._send_tty_cmd)
        tty_layout.addWidget(self.tty_cmd_input)
        self.tty_send_btn = QPushButton("Send via ttyC_AT ▶")
        self.tty_send_btn.setStyleSheet("background-color: #883300; border-color: #ff6600; min-width: 0;")
        self.tty_send_btn.clicked.connect(self._send_tty_cmd)
        tty_layout.addWidget(self.tty_send_btn)
        layout.addWidget(tty_grp)

        # Quick blocked cmds
        quick_grp = QGroupBox("Previously Blocked Commands (PACM-bypassed)")
        quick_layout = QHBoxLayout(quick_grp)
        blocked_cmds = [
            ("+CLAC", "List All Commands"),
            ("+IMS?", "IMS Status"),
            ("+VOLTE?", "VoLTE"),
            ("+CAVIMS?", "CAVIMS"),
            ("+EIMS?", "EIMS"),
            ("+ECAVIMS?", "ECAVIMS"),
            ("+CREG?", "Network Reg"),
            ("+CEREG?", "EPS Reg"),
            ("+CGREG?", "GPRS Reg"),
        ]
        for cmd, tooltip in blocked_cmds:
            btn = QPushButton(cmd)
            btn.setToolTip(tooltip)
            btn.setFixedHeight(26)
            btn.setStyleSheet(
                "min-width:0; padding:2px 6px; font-size:11px; font-family:Consolas;"
                "background-color:#3a0a00; border-color:#aa3300; color:#ffaa66;"
            )
            btn.clicked.connect(lambda checked, c=cmd: self._quick_tty(c))
            quick_layout.addWidget(btn)
        quick_layout.addStretch()
        layout.addWidget(quick_grp)

        # Output
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setStyleSheet(
            "background-color:#0a0800; color:#ff9944; "
            "font-family:'Consolas','Courier New',monospace; font-size:12px;"
        )
        layout.addWidget(self.output, 1)

        self.clear_btn.clicked.connect(self.output.clear)
        self.export_btn.clicked.connect(self._export)

    def _detect_adb(self):
        adb = find_adb()
        if adb:
            self.adb_path = adb
            self.adb_path_input.setText(adb)
            # Check device
            connected, serial = adb_check_device(adb)
            if connected:
                self.adb_status_lbl.setText(f"✓ ADB: {serial}")
                self.adb_status_lbl.setStyleSheet("color: #00ff88;")
            else:
                self.adb_status_lbl.setText("ADB found, no device")
                self.adb_status_lbl.setStyleSheet("color: #ffaa44;")
        else:
            self.adb_status_lbl.setText("✗ ADB not found")
            self.adb_status_lbl.setStyleSheet("color: #ff4444;")

    def _get_adb(self):
        path = self.adb_path_input.text().strip() or self.adb_path
        if not path:
            self.output.append('<span style="color:#ff4444;">ADB not found. Install Android SDK platform-tools.</span>')
            return None
        return path

    def _append(self, text, color="#ff9944"):
        self.output.append(f'<span style="color:{color}; white-space:pre;">{text}</span>')

    def _run_investigate(self):
        adb = self._get_adb()
        if not adb:
            return
        self._append("═══ PACM Investigation via ADB Root ═══", "#ffcc44")
        self.adb_cmd_requested.emit("__investigate__")
        # Run in thread
        def _work():
            results = adb_send_at_investigation(adb)
            from PyQt6.QtCore import QMetaObject, Q_ARG, Qt
            for k, v in results.items():
                line = f"{k:<25} {v}"
                self.output.append(f'<span style="color:#ffaa44;">{line}</span>')
            self.output.append("")
            self.output.append('<span style="color:#ff6644;">PACM Explanation:</span>')
            msgs = [
                "+CME Error:PACM(AP),UNREGISTED  → Command NOT in at_distributor whitelist",
                "+CME Error:PACM(AP),MULTIPLE_CMD → Multiple cmds in one line not allowed",
                "",
                "FIX: Use Root tab → Send via ttyC_AT (direct modem, PACM-free)",
                "     Or use 'Stop at_distributor' + send one cmd at a time from COM6",
            ]
            for m in msgs:
                self.output.append(f'<span style="color:#cc8833;">{m}</span>')
        t = threading.Thread(target=_work, daemon=True)
        t.start()

    def _run_probe(self):
        adb = self._get_adb()
        if not adb:
            return
        self._append("═══ Probing PACM-Blocked Commands via ttyC_AT ═══", "#ffcc44")
        cmds = [
            ("Ping", ""),
            ("CLAC", "+CLAC"),
            ("IMS", "+IMS?"),
            ("VoLTE", "+VOLTE?"),
            ("CAVIMS", "+CAVIMS?"),
            ("EIMS", "+EIMS?"),
            ("ECAVIMS", "+ECAVIMS?"),
            ("CREG", "+CREG?"),
            ("CEREG", "+CEREG?"),
            ("CGREG", "+CGREG?"),
            ("Signal", "+CSQ"),
            ("IMSI", "+CIMI"),
        ]
        def _work():
            for name, cmd in cmds:
                self.output.append(f'<span style="color:#ff9944;">▶ AT{cmd} ({name})</span>')
                result = adb_send_at_ttycat(adb, cmd, timeout=4)
                color = "#00ff88" if ("OK" in result or result.strip()) else "#ff4444"
                self.output.append(f'<span style="color:{color};">{result or "(no response)"}</span>')
                self.output.append("")
        t = threading.Thread(target=_work, daemon=True)
        t.start()

    def _stop_atd(self):
        adb = self._get_adb()
        if not adb:
            return
        self._append("Stopping at_distributor...", "#ffcc44")
        def _work():
            r = adb_root_cmd(adb, "setprop ctl.stop at_distributor; sleep 2; ps -A | grep at_dist | wc -l")
            self._append(f"at_distributor running count: {r}", "#ff9944")
            self._append("⚠ COM6 may disconnect temporarily. Restart when done.", "#ffaa00")
        t = threading.Thread(target=_work, daemon=True)
        t.start()

    def _start_atd(self):
        adb = self._get_adb()
        if not adb:
            return
        self._append("Starting at_distributor...", "#ffcc44")
        def _work():
            r = adb_root_cmd(adb, "setprop ctl.start at_distributor; sleep 2; ps -A | grep at_dist")
            self._append(f"Status: {r}", "#00ff88")
        t = threading.Thread(target=_work, daemon=True)
        t.start()

    def _quick_tty(self, cmd):
        self.tty_cmd_input.setText(cmd)
        self._send_tty_cmd()

    def _send_tty_cmd(self):
        adb = self._get_adb()
        if not adb:
            return
        cmd = self.tty_cmd_input.text().strip()
        self.tty_cmd_input.clear()
        self._append(f"▶ AT{cmd}  [via ttyC_AT, no PACM]", "#ffcc44")
        def _work():
            result = adb_send_at_ttycat(adb, cmd, timeout=5)
            color = "#00ff88" if "OK" in result else "#ff9944"
            self._append(result or "(no response)", color)
            self._append("")
        t = threading.Thread(target=_work, daemon=True)
        t.start()

    def _export(self):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Root Log", "galaxy_root_log.txt", "Text files (*.txt)"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.output.toPlainText())

    def get_text(self):
        return self.output.toPlainText()


# ─────────────────────────── Worker Threads ──────────────────────────────────
class ATWorker(QThread):
    """Generic AT command worker thread."""
    result = pyqtSignal(str, object)   # (task_name, result_data)
    error = pyqtSignal(str, str)       # (task_name, error_msg)
    progress = pyqtSignal(str)         # status message

    def __init__(self, task, port, cmd=None):
        super().__init__()
        self.task = task
        self.port = port
        self.cmd = cmd

    def run(self):
        try:
            self.progress.emit(f"Running: {self.task}...")
            if self.task == "ping":
                ok = ping_at(self.port)
                self.result.emit(self.task, ok)
            elif self.task == "basic_info":
                data = get_basic_info(self.port)
                self.result.emit(self.task, data)
            elif self.task == "devconinfo":
                data = dump_devconinfo(self.port)
                self.result.emit(self.task, data)
            elif self.task == "phonebook":
                data = dump_phonebook(self.port)
                self.result.emit(self.task, data)
            elif self.task == "iccid":
                data = dump_iccid(self.port)
                self.result.emit(self.task, data)
            elif self.task == "network_info":
                data = dump_network_info(self.port)
                self.result.emit(self.task, data)
            elif self.task == "custom":
                data = write_at_cmd(self.port, self.cmd, maxlines=20, timeout=3)
                self.result.emit(self.task, data)
            elif self.task == "verbose_error":
                write_at_cmd(self.port, VERBOSE_ERROR, timeout=1)
                self.result.emit(self.task, "Verbose error mode enabled")
            elif self.task == "download_mode":
                data = write_at_cmd(self.port, DOWNLOAD_MODE, timeout=3)
                self.result.emit(self.task, data)
        except Exception as e:
            self.error.emit(self.task, str(e))


# ─────────────────────────── Device Panel Widget ─────────────────────────────
class DevicePanel(QFrame):
    connect_requested = pyqtSignal(str)
    disconnect_requested = pyqtSignal()
    refresh_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("devicePanel")
        self._build_ui()
        self._refresh_ports()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Title
        title = QLabel("📱 Galaxy AT Tool")
        title.setStyleSheet("color: #e94560; font-size: 16px; font-weight: bold;")
        layout.addWidget(title)

        # Status indicator row
        status_row = QHBoxLayout()
        self.status_dot = QFrame()
        self.status_dot.setObjectName("statusIndicator")
        self.status_dot.setStyleSheet("background-color: #555577; border-radius: 7px;")
        status_row.addWidget(self.status_dot)
        self.status_lbl = QLabel("Not connected")
        self.status_lbl.setObjectName("portLabel")
        status_row.addWidget(self.status_lbl)
        status_row.addStretch()
        layout.addLayout(status_row)

        # Device info display
        self.device_name_lbl = QLabel("—")
        self.device_name_lbl.setObjectName("deviceLabel")
        self.device_name_lbl.setWordWrap(True)
        layout.addWidget(self.device_name_lbl)

        layout.addWidget(self._hline())

        # COM Port selector
        port_grp = QGroupBox("COM Port")
        port_layout = QVBoxLayout(port_grp)

        port_row = QHBoxLayout()
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(130)
        port_row.addWidget(self.port_combo)

        refresh_btn = QPushButton("🔄")
        refresh_btn.setObjectName("refreshBtn")
        refresh_btn.setFixedSize(36, 32)
        refresh_btn.setToolTip("Refresh COM ports")
        refresh_btn.clicked.connect(self._refresh_ports)
        port_row.addWidget(refresh_btn)
        port_layout.addLayout(port_row)

        self.port_desc_lbl = QLabel("")
        self.port_desc_lbl.setStyleSheet("color: #6080a0; font-size: 11px;")
        self.port_desc_lbl.setWordWrap(True)
        port_layout.addWidget(self.port_desc_lbl)
        self.port_combo.currentIndexChanged.connect(self._port_selected)
        layout.addWidget(port_grp)

        # Connect / Disconnect buttons
        self.connect_btn = QPushButton("⚡ Connect")
        self.connect_btn.setObjectName("connectBtn")
        self.connect_btn.clicked.connect(self._on_connect)
        layout.addWidget(self.connect_btn)

        self.disconnect_btn = QPushButton("✖ Disconnect")
        self.disconnect_btn.setObjectName("disconnectBtn")
        self.disconnect_btn.clicked.connect(self.disconnect_requested.emit)
        self.disconnect_btn.setEnabled(False)
        layout.addWidget(self.disconnect_btn)

        layout.addWidget(self._hline())

        # Connected device details box
        self.details_grp = QGroupBox("Device Details")
        self.details_layout = QGridLayout(self.details_grp)
        self.details_layout.setSpacing(4)
        self._details_labels = {}
        for i, key in enumerate(["Model", "IMEI", "Battery", "Signal Quality", "Operator"]):
            k_lbl = QLabel(key + ":")
            k_lbl.setStyleSheet("color: #6080a0; font-size: 11px;")
            v_lbl = QLabel("—")
            v_lbl.setStyleSheet("color: #e0e0e0; font-size: 11px;")
            v_lbl.setWordWrap(True)
            self.details_layout.addWidget(k_lbl, i, 0)
            self.details_layout.addWidget(v_lbl, i, 1)
            self._details_labels[key] = v_lbl
        layout.addWidget(self.details_grp)
        self.details_grp.setVisible(False)

        layout.addStretch()

    def _hline(self):
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #2d2d5e;")
        return line

    def _refresh_ports(self):
        self.port_combo.clear()
        ports = serial.tools.list_ports.comports()
        if not ports:
            self.port_combo.addItem("(No ports found)", "")
        for p in ports:
            self.port_combo.addItem(p.device, p.description)
        # Auto-select COM6 if present
        for i in range(self.port_combo.count()):
            if "COM6" in self.port_combo.itemText(i):
                self.port_combo.setCurrentIndex(i)
                break

    def _port_selected(self, idx):
        desc = self.port_combo.itemData(idx)
        self.port_desc_lbl.setText(desc or "")

    def _on_connect(self):
        port = self.port_combo.currentText().split()[0] if self.port_combo.currentText() else ""
        if port:
            self.connect_requested.emit(port)

    def set_connected(self, port, device_name=""):
        self.status_dot.setStyleSheet("background-color: #00ff88; border-radius: 7px;")
        self.status_lbl.setText(f"Connected ({port})")
        self.device_name_lbl.setText(device_name or port)
        self.connect_btn.setEnabled(False)
        self.disconnect_btn.setEnabled(True)
        self.details_grp.setVisible(True)

    def set_disconnected(self):
        self.status_dot.setStyleSheet("background-color: #ff4444; border-radius: 7px;")
        self.status_lbl.setText("Disconnected")
        self.device_name_lbl.setText("—")
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.details_grp.setVisible(False)
        for lbl in self._details_labels.values():
            lbl.setText("—")

    def set_connecting(self):
        self.status_dot.setStyleSheet("background-color: #ffaa00; border-radius: 7px;")
        self.status_lbl.setText("Connecting...")
        self.connect_btn.setEnabled(False)

    def update_detail(self, key, value):
        if key in self._details_labels:
            # Clean up the value
            clean = value.strip().replace("\r", "").split("\n")[-1]
            self._details_labels[key].setText(clean[:40])


# ─────────────────────────── Tabs ─────────────────────────────────────────────
class InfoTableTab(QWidget):
    """Generic key-value table tab."""
    def __init__(self, title, fetch_fn_name, btn_label="🔄 Fetch"):
        super().__init__()
        self.fetch_fn_name = fetch_fn_name
        self._build_ui(title, btn_label)

    def _build_ui(self, title, btn_label):
        layout = QVBoxLayout(self)

        hdr = QHBoxLayout()
        lbl = QLabel(title)
        lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #a0c4ff;")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.fetch_btn = QPushButton(btn_label)
        self.fetch_btn.setObjectName("refreshBtn")
        hdr.addWidget(self.fetch_btn)
        self.export_btn = QPushButton("💾 Export")
        hdr.addWidget(self.export_btn)
        layout.addLayout(hdr)

        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Field", "Value"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("QTableWidget::item:alternate { background-color: #111828; }")
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

    def populate(self, data: dict):
        self.table.setRowCount(0)
        for key, val in data.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            k_item = QTableWidgetItem(str(key))
            k_item.setForeground(QColor("#a0c4ff"))
            k_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            v_item = QTableWidgetItem(str(val).strip())
            v_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 0, k_item)
            self.table.setItem(row, 1, v_item)

    def get_text(self):
        lines = []
        for row in range(self.table.rowCount()):
            k = self.table.item(row, 0).text() if self.table.item(row, 0) else ""
            v = self.table.item(row, 1).text() if self.table.item(row, 1) else ""
            lines.append(f"{k}: {v}")
        return "\n".join(lines)


class TextOutputTab(QWidget):
    """Tab that shows a text area output."""
    def __init__(self, title, fetch_fn_name, btn_label="🔄 Fetch"):
        super().__init__()
        self.fetch_fn_name = fetch_fn_name
        self._build_ui(title, btn_label)

    def _build_ui(self, title, btn_label):
        layout = QVBoxLayout(self)

        hdr = QHBoxLayout()
        lbl = QLabel(title)
        lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #a0c4ff;")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.fetch_btn = QPushButton(btn_label)
        self.fetch_btn.setObjectName("refreshBtn")
        hdr.addWidget(self.fetch_btn)
        self.clear_btn = QPushButton("🗑 Clear")
        hdr.addWidget(self.clear_btn)
        self.export_btn = QPushButton("💾 Export")
        hdr.addWidget(self.export_btn)
        layout.addLayout(hdr)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output)
        self.clear_btn.clicked.connect(self.output.clear)

    def set_text(self, text):
        self.output.setPlainText(text)

    def append(self, text):
        self.output.append(text)

    def get_text(self):
        return self.output.toPlainText()


class PhonebookTab(QWidget):
    """Phonebook tab with sortable table."""
    def __init__(self):
        super().__init__()
        self.fetch_fn_name = "phonebook"
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        hdr = QHBoxLayout()
        lbl = QLabel("📇 SIM Phonebook")
        lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #a0c4ff;")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.count_lbl = QLabel("0 entries")
        self.count_lbl.setStyleSheet("color: #6080a0;")
        hdr.addWidget(self.count_lbl)
        self.fetch_btn = QPushButton("🔄 Fetch Phonebook")
        self.fetch_btn.setObjectName("refreshBtn")
        hdr.addWidget(self.fetch_btn)
        self.export_btn = QPushButton("💾 Export")
        hdr.addWidget(self.export_btn)
        layout.addLayout(hdr)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Index", "Number", "Type", "Name"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("QTableWidget::item:alternate { background-color: #111828; }")
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)
        layout.addWidget(self.table)

    def populate(self, entries):
        self.table.setRowCount(0)
        for entry in entries:
            row = self.table.rowCount()
            self.table.insertRow(row)
            for col, key in enumerate(["Index", "Number", "Type", "Name"]):
                item = QTableWidgetItem(str(entry.get(key, "")))
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.table.setItem(row, col, item)
        self.count_lbl.setText(f"{len(entries)} entries")

    def get_text(self):
        lines = []
        for row in range(self.table.rowCount()):
            parts = [self.table.item(row, c).text() for c in range(4) if self.table.item(row, c)]
            lines.append("\t".join(parts))
        return "\n".join(lines)


class ATShellTab(QWidget):
    """Interactive AT shell tab."""
    command_sent = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.fetch_fn_name = None
        self.history = []
        self.hist_idx = -1
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        hdr = QHBoxLayout()
        lbl = QLabel("🖥️ AT Command Shell")
        lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #a0c4ff;")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.clear_btn = QPushButton("🗑 Clear")
        hdr.addWidget(self.clear_btn)
        self.export_btn = QPushButton("💾 Export")
        hdr.addWidget(self.export_btn)
        layout.addLayout(hdr)

        # Quick commands toolbar
        qc_grp = QGroupBox("Quick Commands")
        qc_layout = QHBoxLayout(qc_grp)
        quick_cmds = [
            ("AT Ping", ""),
            ("Verbose Errors", "+CMEE=2"),
            ("Signal", "+CSQ"),
            ("Operator", "+COPS?"),
            ("IMEI", "+GSN"),
            ("Model", "+GMM"),
            ("Battery", "+CBC"),
            ("Clock", "+CCLK?"),
            ("Network Reg.", "+CREG?"),
        ]
        for label, cmd in quick_cmds:
            btn = QPushButton(label)
            btn.setFixedHeight(28)
            btn.setStyleSheet("min-width: 0; padding: 3px 8px; font-size: 11px;")
            btn.clicked.connect(lambda checked, c=cmd: self._send_quick(c))
            qc_layout.addWidget(btn)
        qc_layout.addStretch()
        layout.addWidget(qc_grp)

        # Output area
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setStyleSheet(
            "background-color: #060e1a; color: #00ff88; "
            "font-family: 'Consolas','Courier New',monospace; font-size: 12px;"
        )
        layout.addWidget(self.output, 1)

        # Input row
        input_row = QHBoxLayout()
        prefix = QLabel("AT")
        prefix.setStyleSheet("color: #e94560; font-weight: bold; font-size: 14px; font-family: Consolas;")
        input_row.addWidget(prefix)
        self.cmd_input = QLineEdit()
        self.cmd_input.setPlaceholderText("Type command suffix (e.g. +CSQ  or  E0  or  +COPS?)")
        self.cmd_input.returnPressed.connect(self._on_send)
        self.cmd_input.installEventFilter(self)
        input_row.addWidget(self.cmd_input)
        self.send_btn = QPushButton("Send ▶")
        self.send_btn.setObjectName("sendBtn")
        self.send_btn.clicked.connect(self._on_send)
        input_row.addWidget(self.send_btn)
        layout.addLayout(input_row)

        self.clear_btn.clicked.connect(self.output.clear)

    def _send_quick(self, cmd):
        self.cmd_input.setText(cmd)
        self._on_send()

    def _on_send(self):
        cmd = self.cmd_input.text().strip()
        self.history.append(cmd)
        self.hist_idx = len(self.history)
        self.cmd_input.clear()
        self.command_sent.emit(cmd)

    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        from PyQt6.QtGui import QKeyEvent
        if obj == self.cmd_input and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key == Qt.Key.Key_Up and self.history:
                self.hist_idx = max(0, self.hist_idx - 1)
                self.cmd_input.setText(self.history[self.hist_idx])
                return True
            elif key == Qt.Key.Key_Down and self.history:
                self.hist_idx = min(len(self.history), self.hist_idx + 1)
                self.cmd_input.setText(
                    self.history[self.hist_idx] if self.hist_idx < len(self.history) else ""
                )
                return True
        return super().eventFilter(obj, event)

    def append_cmd(self, cmd):
        self.output.append(
            f'<span style="color:#ffaa00; font-weight:bold;">▶ AT{cmd}</span>'
        )

    def append_response(self, resp):
        lines = resp.split("\n")
        html_lines = []
        for ln in lines:
            ln = ln.strip()
            if not ln:
                continue
            if ln == "OK":
                html_lines.append(f'<span style="color:#00ff88;">✓ {ln}</span>')
            elif "ERROR" in ln:
                html_lines.append(f'<span style="color:#ff4444;">✗ {ln}</span>')
            else:
                html_lines.append(f'<span style="color:#c0e0ff;">{ln}</span>')
        self.output.append("<br>".join(html_lines) if html_lines else
                           '<span style="color:#555577;">(empty response)</span>')

    def append_error(self, msg):
        self.output.append(f'<span style="color:#ff4444;">⚠ Error: {msg}</span>')

    def get_text(self):
        return self.output.toPlainText()


# ─────────────────────────── Main Window ─────────────────────────────────────
class GalaxyATWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Galaxy AT Tool — Samsung Galaxy M32 5G")
        self.resize(1280, 820)
        self.port = None
        self.workers = []
        self._build_ui()
        self._setup_auto_detect()

    def _build_ui(self):
        # ── Toolbar ──
        toolbar = QToolBar("Main Toolbar")
        toolbar.setIconSize(QSize(18, 18))
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        toolbar.addWidget(QLabel("  "))
        self.tb_connect = QAction("⚡ Connect", self)
        self.tb_connect.triggered.connect(lambda: self.device_panel._on_connect())
        toolbar.addAction(self.tb_connect)
        toolbar.addSeparator()

        self.tb_refresh = QAction("🔄 Refresh All", self)
        self.tb_refresh.triggered.connect(self._fetch_all)
        self.tb_refresh.setEnabled(False)
        toolbar.addAction(self.tb_refresh)

        self.tb_export = QAction("💾 Export All", self)
        self.tb_export.triggered.connect(self._export_all)
        self.tb_export.setEnabled(False)
        toolbar.addAction(self.tb_export)

        toolbar.addSeparator()
        self.tb_dl = QAction("⚠ Download Mode", self)
        self.tb_dl.triggered.connect(self._try_download_mode)
        self.tb_dl.setEnabled(False)
        toolbar.addAction(self.tb_dl)

        toolbar.addSeparator()
        about_action = QAction("ℹ About", self)
        about_action.triggered.connect(self._show_about)
        toolbar.addAction(about_action)

        # ── Central Widget ──
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # ── Left Device Panel ──
        self.device_panel = DevicePanel()
        self.device_panel.setFixedWidth(260)
        self.device_panel.connect_requested.connect(self._connect)
        self.device_panel.disconnect_requested.connect(self._disconnect)
        main_layout.addWidget(self.device_panel)

        # ── Right Tab Area ──
        right = QVBoxLayout()
        main_layout.addLayout(right, 1)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(4)
        self.progress.setVisible(False)
        right.addWidget(self.progress)

        self.tabs = QTabWidget()
        right.addWidget(self.tabs, 1)

        # Tab: Device Info
        self.tab_devinfo = InfoTableTab("📋 Device Info", "basic_info")
        self.tab_devinfo.fetch_btn.clicked.connect(
            lambda: self._run_task("basic_info")
        )
        self.tab_devinfo.export_btn.clicked.connect(
            lambda: self._export_text("Device Info", self.tab_devinfo.get_text())
        )
        self.tabs.addTab(self.tab_devinfo, "📋 Device Info")

        # Tab: AT+DEVCONINFO
        self.tab_devcon = InfoTableTab("🏷 DEVCONINFO (Samsung)", "devconinfo")
        self.tab_devcon.fetch_btn.clicked.connect(
            lambda: self._run_task("devconinfo")
        )
        self.tab_devcon.export_btn.clicked.connect(
            lambda: self._export_text("DevConInfo", self.tab_devcon.get_text())
        )
        self.tabs.addTab(self.tab_devcon, "🏷 DEVCONINFO")

        # Tab: Network Info (SIM EFs)
        self.tab_network = TextOutputTab("🌐 Network/SIM Info (CRSM)", "network_info")
        self.tab_network.fetch_btn.clicked.connect(
            lambda: self._run_task("network_info")
        )
        self.tab_network.export_btn.clicked.connect(
            lambda: self._export_text("Network Info", self.tab_network.get_text())
        )
        self.tabs.addTab(self.tab_network, "🌐 Network Info")

        # Tab: ICCID
        self.tab_iccid = TextOutputTab("🪪 ICCID", "iccid")
        self.tab_iccid.fetch_btn.clicked.connect(
            lambda: self._run_task("iccid")
        )
        self.tab_iccid.export_btn.clicked.connect(
            lambda: self._export_text("ICCID", self.tab_iccid.get_text())
        )
        self.tabs.addTab(self.tab_iccid, "🪪 ICCID")

        # Tab: Phonebook
        self.tab_phonebook = PhonebookTab()
        self.tab_phonebook.fetch_btn.clicked.connect(
            lambda: self._run_task("phonebook")
        )
        self.tab_phonebook.export_btn.clicked.connect(
            lambda: self._export_text("Phonebook", self.tab_phonebook.get_text())
        )
        self.tabs.addTab(self.tab_phonebook, "📇 Phonebook")

        # Tab: AT Shell
        self.tab_shell = ATShellTab()
        self.tab_shell.command_sent.connect(self._send_shell_cmd)
        self.tab_shell.export_btn.clicked.connect(
            lambda: self._export_text("AT Shell Log", self.tab_shell.get_text())
        )
        self.tabs.addTab(self.tab_shell, "🖥️ AT Shell")

        # Tab: Root/ADB Mode (PACM Bypass)
        self.tab_root = RootADBTab()
        self.tab_root.export_btn.clicked.connect(
            lambda: self._export_text("Root ADB Log", self.tab_root.get_text())
        )
        self.tabs.addTab(self.tab_root, "🔓 Root/ADB")


        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready. Select a COM port and click Connect.")

    def _setup_auto_detect(self):
        """Check if COM6 is available and pre-fill."""
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if "COM6" in ports:
            self.status.showMessage("Samsung Galaxy detected on COM6! Click Connect to start.")

    def _set_controls_enabled(self, enabled):
        """Enable/disable all fetch buttons when connected/disconnected."""
        self.tab_devinfo.fetch_btn.setEnabled(enabled)
        self.tab_devcon.fetch_btn.setEnabled(enabled)
        self.tab_network.fetch_btn.setEnabled(enabled)
        self.tab_iccid.fetch_btn.setEnabled(enabled)
        self.tab_phonebook.fetch_btn.setEnabled(enabled)
        self.tab_shell.send_btn.setEnabled(enabled)
        self.tab_shell.cmd_input.setEnabled(enabled)
        self.tb_refresh.setEnabled(enabled)
        self.tb_export.setEnabled(enabled)
        self.tb_dl.setEnabled(enabled)

    def _connect(self, port):
        self.port = port
        self.device_panel.set_connecting()
        self.status.showMessage(f"Connecting to {port}...")
        self.progress.setVisible(True)
        self._run_task("ping")

    def _disconnect(self):
        self.port = None
        self.device_panel.set_disconnected()
        self._set_controls_enabled(False)
        self.status.showMessage("Disconnected.")
        self.progress.setVisible(False)

    def _run_task(self, task, cmd=None):
        if not self.port:
            self.status.showMessage("Not connected. Please connect first.")
            return
        self.progress.setVisible(True)
        worker = ATWorker(task, self.port, cmd=cmd)
        worker.result.connect(self._on_result)
        worker.error.connect(self._on_error)
        worker.progress.connect(lambda m: self.status.showMessage(m))
        worker.finished.connect(lambda: self.progress.setVisible(False))
        self.workers.append(worker)
        worker.start()

    def _on_result(self, task, data):
        self.progress.setVisible(False)

        if task == "ping":
            if data:
                self.device_panel.set_connected(self.port, f"Samsung Galaxy — {self.port}")
                self._set_controls_enabled(True)
                self.status.showMessage(f"✓ Connected to {self.port}")
                # Auto-fetch basic info
                write_at_cmd(self.port, "+CMEE=2", timeout=1)
                self._run_task("basic_info")
            else:
                self.device_panel.set_disconnected()
                self.port = None
                self.status.showMessage("⚠ Device not responding. Ensure phone is unlocked.")
                QMessageBox.warning(self, "Connection Failed",
                    "Device did not respond to AT ping.\n\n"
                    "Please ensure:\n"
                    "• Samsung USB drivers are installed\n"
                    "• Phone screen is unlocked\n"
                    "• Correct COM port is selected")

        elif task == "basic_info":
            self.tab_devinfo.populate(data)
            # Update side panel details
            for key in ["Model", "IMEI", "Battery", "Signal Quality", "Operator"]:
                if key in data:
                    self.device_panel.update_detail(key, data[key])
            # Update window title with model
            model = data.get("Model", "").strip()
            if model and model != "(empty)":
                clean_model = [l for l in model.split("\n") if l.strip() and l.strip() != "OK"]
                if clean_model:
                    self.setWindowTitle(f"Galaxy AT Tool — {clean_model[-1]} ({self.port})")
            self.status.showMessage("✓ Device info loaded.")

        elif task == "devconinfo":
            self.tab_devcon.populate(data)
            self.status.showMessage("✓ DEVCONINFO loaded.")

        elif task == "network_info":
            self.tab_network.set_text(data)
            self.status.showMessage("✓ Network/SIM info loaded.")

        elif task == "iccid":
            self.tab_iccid.set_text(data)
            self.status.showMessage("✓ ICCID loaded.")

        elif task == "phonebook":
            self.tab_phonebook.populate(data)
            self.status.showMessage(f"✓ Phonebook loaded ({len(data)} entries).")

        elif task == "custom":
            self.tab_shell.append_response(str(data))
            self.status.showMessage("✓ Command sent.")

        elif task == "download_mode":
            self.status.showMessage(f"Download mode response: {data}")

    def _on_error(self, task, msg):
        self.progress.setVisible(False)
        if task == "ping":
            self.device_panel.set_disconnected()
            self.port = None
            self.status.showMessage(f"⚠ Connection error: {msg}")
            QMessageBox.critical(self, "Connection Error",
                f"Failed to open {self.port}:\n{msg}\n\n"
                "Check that the port is correct and not used by another app.")
        elif task == "custom":
            self.tab_shell.append_error(msg)
        else:
            self.status.showMessage(f"⚠ Error ({task}): {msg}")

    def _send_shell_cmd(self, cmd):
        if not self.port:
            self.tab_shell.append_error("Not connected.")
            return
        self.tab_shell.append_cmd(cmd)
        self._run_task("custom", cmd=cmd)

    def _fetch_all(self):
        """Fetch all tabs sequentially."""
        for task in ["basic_info", "devconinfo", "iccid", "network_info", "phonebook"]:
            self._run_task(task)

    def _try_download_mode(self):
        reply = QMessageBox.question(
            self, "Download Mode",
            "Send AT+FUS? to enter Download Mode?\n\nThis may reboot the device.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._run_task("custom", cmd="+FUS?")

    def _export_all(self):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, "Export All Data", f"galaxy_at_dump_{self.port}.txt",
            "Text files (*.txt)"
        )
        if not path:
            return
        sections = [
            ("Device Info", self.tab_devinfo.get_text()),
            ("DEVCONINFO", self.tab_devcon.get_text()),
            ("Network Info", self.tab_network.get_text()),
            ("ICCID", self.tab_iccid.get_text()),
            ("Phonebook", self.tab_phonebook.get_text()),
            ("AT Shell Log", self.tab_shell.get_text()),
        ]
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"Galaxy AT Tool Export — {self.port}\n")
            f.write("=" * 60 + "\n\n")
            for name, content in sections:
                f.write(f"\n{'='*60}\n{name}\n{'='*60}\n")
                f.write(content + "\n")
        self.status.showMessage(f"✓ Exported to {path}")

    def _export_text(self, name, text):
        from PyQt6.QtWidgets import QFileDialog
        safe_name = name.lower().replace(" ", "_")
        path, _ = QFileDialog.getSaveFileName(
            self, f"Export {name}",
            f"galaxy_{safe_name}.txt", "Text files (*.txt)"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"Galaxy AT Tool — {name}\n{'='*60}\n\n")
                f.write(text)
            self.status.showMessage(f"✓ Exported to {path}")

    def _show_about(self):
        QMessageBox.information(
            self, "About Galaxy AT Tool",
            "Galaxy AT Tool — PyQt6 GUI\n\n"
            "Interact with Samsung Galaxy phones over USB serial using AT commands.\n\n"
            "Original script by Alwin Peppels\n"
            "Python 3 + PyQt6 GUI by AI assistant\n\n"
            "Supported: Samsung Galaxy M32 5G and other Samsung Galaxy devices\n\n"
            "Reference: https://atcommands.org/\n"
            "CVE-2016-4030 — Samsung Galaxy AT modem exposure"
        )

    def closeEvent(self, event):
        for w in self.workers:
            if w.isRunning():
                w.terminate()
        event.accept()


# ─────────────────────────── Entry Point ─────────────────────────────────────
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Galaxy AT Tool")
    app.setStyleSheet(DARK_STYLE)

    # Set app-wide font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    window = GalaxyATWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
