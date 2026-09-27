import sys
import os
import subprocess
import re
import time
import threading
import json
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *

try:
    from galaxy_modem_backend import ModemBackend, ModemStatus, SignalInfo
    from galaxy_wifi_backend import WifiBackend, HotspotConfig, HotspotClient
    from galaxy_network_backend import NetworkBackend, FirewallRule, InterfaceInfo
except ImportError as e:
    print(f'Backend import error: {e}')

ADB = r'C:\Users\visha\AppData\Local\Android\Sdk\platform-tools\adb.exe'

# Theme Colors
DARK_BG = '#1a1a2e'
DARK_PANEL = '#16213e'
DARK_CARD = '#0f3460'
ACCENT = '#e94560'
ACCENT2 = '#533483'
TEXT = '#eaeaea'
TEXT_DIM = '#888888'
SUCCESS = '#00b894'
WARN = '#fdcb6e'
ERROR = '#d63031'
BLUE = '#0984e3'

STYLESHEET = f"""
QWidget {{
    background-color: {DARK_BG};
    color: {TEXT};
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}}
QTabWidget::pane {{
    border: 1px solid {DARK_CARD};
    background-color: {DARK_PANEL};
    border-radius: 4px;
}}
QTabBar::tab {{
    background-color: {DARK_BG};
    color: {TEXT_DIM};
    padding: 10px 20px;
    border: none;
    border-right: 2px solid transparent;
}}
QTabBar::tab:selected {{
    color: {TEXT};
    background-color: {DARK_PANEL};
    border-right: 3px solid {ACCENT};
    font-weight: bold;
}}
QTabBar::tab:hover {{
    background-color: {DARK_CARD};
}}
QGroupBox {{
    border: 1px solid {DARK_CARD};
    border-radius: 6px;
    margin-top: 20px;
    padding-top: 10px;
    background-color: {DARK_PANEL};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
    color: {ACCENT};
    font-weight: bold;
}}
QPushButton {{
    background-color: {DARK_CARD};
    color: {TEXT};
    border: none;
    border-radius: 4px;
    padding: 8px 16px;
    font-weight: bold;
}}
QPushButton:hover {{
    background-color: {ACCENT2};
}}
QPushButton:pressed {{
    background-color: {ACCENT};
}}
QPushButton.success {{
    background-color: {SUCCESS};
    color: #000;
}}
QPushButton.danger {{
    background-color: {ERROR};
}}
QPushButton.warn {{
    background-color: {WARN};
    color: #000;
}}
QPushButton.blue {{
    background-color: {BLUE};
}}
QLineEdit, QTextEdit, QPlainTextEdit {{
    background-color: {DARK_BG};
    border: 1px solid {DARK_CARD};
    border-radius: 4px;
    padding: 6px;
    color: {TEXT};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 1px solid {ACCENT};
}}
QComboBox {{
    background-color: {DARK_BG};
    border: 1px solid {DARK_CARD};
    border-radius: 4px;
    padding: 6px;
    color: {TEXT};
}}
QComboBox::drop-down {{
    border: none;
}}
QComboBox QAbstractItemView {{
    background-color: {DARK_BG};
    selection-background-color: {ACCENT2};
}}
QLabel.header {{
    font-size: 16px;
    font-weight: bold;
    color: {ACCENT};
}}
QLabel.value {{
    font-weight: bold;
    color: {TEXT};
}}
QLabel.warn {{
    color: {WARN};
}}
QLabel.error {{
    color: {ERROR};
}}
QCheckBox {{
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 1px solid {DARK_CARD};
    border-radius: 3px;
    background-color: {DARK_BG};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT};
    border-color: {ACCENT};
}}
QSlider::groove:horizontal {{
    height: 6px;
    background: {DARK_CARD};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: {ACCENT};
    width: 14px;
    margin-top: -4px;
    margin-bottom: -4px;
    border-radius: 7px;
}}
QProgressBar {{
    border: 1px solid {DARK_CARD};
    border-radius: 4px;
    text-align: center;
    background-color: {DARK_BG};
}}
QProgressBar::chunk {{
    background-color: {BLUE};
    width: 1px;
}}
QTableWidget {{
    background-color: {DARK_BG};
    alternate-background-color: {DARK_PANEL};
    border: 1px solid {DARK_CARD};
    gridline-color: {DARK_CARD};
}}
QHeaderView::section {{
    background-color: {DARK_CARD};
    color: {TEXT};
    padding: 6px;
    border: none;
    border-right: 1px solid {DARK_PANEL};
    font-weight: bold;
}}
QScrollBar:vertical {{
    border: none;
    background: {DARK_BG};
    width: 12px;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: {DARK_CARD};
    min-height: 20px;
    border-radius: 6px;
}}
QScrollBar::handle:vertical:hover {{
    background: {ACCENT2};
}}
QSplitter::handle {{
    background-color: {DARK_CARD};
    width: 4px;
}}
"""

class Worker(QThread):
    result = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            res = self.fn(*self.args, **self.kwargs)
            self.result.emit(res)
        except Exception as e:
            self.error.emit(str(e))

class StatusIndicator(QWidget):
    def __init__(self, label: str):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.dot = QLabel('⬤')
        self.dot.setFont(QFont('Arial', 10))
        self.lbl = QLabel(label)
        self.val = QLabel('')
        self.val.setProperty('class', 'value')
        layout.addWidget(self.dot)
        layout.addWidget(self.lbl)
        layout.addWidget(self.val)
        layout.addStretch()
        self.set_state('unknown')

    def set_state(self, state: str, value: str = ''):
        if state == 'ok':
            self.dot.setStyleSheet(f'color: {SUCCESS};')
        elif state == 'error':
            self.dot.setStyleSheet(f'color: {ERROR};')
        elif state == 'warn':
            self.dot.setStyleSheet(f'color: {WARN};')
        else:
            self.dot.setStyleSheet(f'color: {TEXT_DIM};')
        self.val.setText(value)

class ToggleButton(QPushButton):
    toggled_state = pyqtSignal(bool)

    def __init__(self, text: str):
        super().__init__(text)
        self.setCheckable(True)
        self.clicked.connect(self._on_click)
        self._update_style()

    def _on_click(self):
        self._update_style()
        self.toggled_state.emit(self.isChecked())

    def set_state(self, state: bool):
        self.setChecked(state)
        self._update_style()

    def _update_style(self):
        if self.isChecked():
            self.setStyleSheet(f'background-color: {SUCCESS}; color: #000;')
        else:
            self.setStyleSheet(f'background-color: {DARK_CARD}; color: {TEXT};')

class SignalMeter(QWidget):
    def __init__(self, title: str, min_val: int, max_val: int, unit: str = ''):
        super().__init__()
        self.min_val = min_val
        self.max_val = max_val
        self.unit = unit
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        header = QHBoxLayout()
        self.lbl_title = QLabel(title)
        self.lbl_val = QLabel('--')
        self.lbl_val.setProperty('class', 'value')
        header.addWidget(self.lbl_title)
        header.addStretch()
        header.addWidget(self.lbl_val)
        layout.addLayout(header)
        
        self.progress = QProgressBar()
        self.progress.setRange(min_val, max_val)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(10)
        layout.addWidget(self.progress)

    def set_value(self, val: int):
        self.progress.setValue(val)
        self.lbl_val.setText(f'{val} {self.unit}')
        pct = (val - self.min_val) / (self.max_val - self.min_val) if self.max_val > self.min_val else 0
        if pct > 0.66:
            color = SUCCESS
        elif pct > 0.33:
            color = WARN
        else:
            color = ERROR
        self.progress.setStyleSheet(f'QProgressBar::chunk {{ background-color: {color}; }}')

class ModemStatusTab(QWidget):
    def __init__(self, backend, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = backend
        self.init_ui()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start(10000)
        
    def init_ui(self):
        layout = QHBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left Panel
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        info_group = QGroupBox('Device & Network Info')
        form = QFormLayout(info_group)
        self.lbl_model = QLabel('-')
        self.lbl_android = QLabel('-')
        self.lbl_baseband = QLabel('-')
        self.lbl_ril = QLabel('-')
        self.lbl_operator = QLabel('-')
        self.lbl_plmn = QLabel('-')
        self.lbl_net_type = QLabel('-')
        self.lbl_nr_type = QLabel('-')
        self.lbl_sim1 = QLabel('-')
        self.lbl_sim2 = QLabel('-')
        
        form.addRow('Model:', self.lbl_model)
        form.addRow('Android:', self.lbl_android)
        form.addRow('Baseband:', self.lbl_baseband)
        form.addRow('RIL Version:', self.lbl_ril)
        form.addRow('Operator:', self.lbl_operator)
        form.addRow('PLMN:', self.lbl_plmn)
        form.addRow('Network Type:', self.lbl_net_type)
        form.addRow('NR Type:', self.lbl_nr_type)
        form.addRow('SIM1 State:', self.lbl_sim1)
        form.addRow('SIM2 State:', self.lbl_sim2)
        left_layout.addWidget(info_group)
        
        imei_group = QGroupBox('IMEI')
        imei_layout = QVBoxLayout(imei_group)
        self.btn_imei = QPushButton('Read IMEI')
        imei_layout.addWidget(self.btn_imei)
        left_layout.addWidget(imei_group)
        left_layout.addStretch()
        
        # Right Panel
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        signal_group = QGroupBox('Signal Metrics')
        sig_grid = QGridLayout(signal_group)
        self.meter_rsrp = SignalMeter('RSRP', -140, -44, 'dBm')
        self.meter_rsrq = SignalMeter('RSRQ', -20, -3, 'dB')
        self.meter_sinr = SignalMeter('SINR', -20, 30, 'dB')
        self.meter_rssi = SignalMeter('RSSI', -110, -50, 'dBm')
        sig_grid.addWidget(self.meter_rsrp, 0, 0)
        sig_grid.addWidget(self.meter_rsrq, 0, 1)
        sig_grid.addWidget(self.meter_sinr, 1, 0)
        sig_grid.addWidget(self.meter_rssi, 1, 1)
        right_layout.addWidget(signal_group)
        
        ims_group = QGroupBox('IMS Status')
        ims_layout = QVBoxLayout(ims_group)
        self.ind_volte = StatusIndicator('VoLTE')
        self.ind_vowifi = StatusIndicator('VoWiFi')
        self.ind_vilte = StatusIndicator('ViLTE')
        self.ind_vonr = StatusIndicator('VoNR')
        self.ind_endc = StatusIndicator('EN-DC')
        ims_layout.addWidget(self.ind_volte)
        ims_layout.addWidget(self.ind_vowifi)
        ims_layout.addWidget(self.ind_vilte)
        ims_layout.addWidget(self.ind_vonr)
        ims_layout.addWidget(self.ind_endc)
        right_layout.addWidget(ims_group)
        
        cell_group = QGroupBox('Cell Info')
        cell_layout = QVBoxLayout(cell_group)
        self.txt_cell = QPlainTextEdit()
        self.txt_cell.setReadOnly(True)
        cell_layout.addWidget(self.txt_cell)
        right_layout.addWidget(cell_group)
        
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        layout.addWidget(splitter)
        
    def refresh_data(self):
        # Stub for dynamic updates
        pass

class BandControlTab(QWidget):
    def __init__(self, backend, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = backend
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel('Network Mode:'))
        self.cmb_mode = QComboBox()
        self.cmb_mode.addItems([
            '5G+4G+3G+2G (Default)',
            '5G+4G+3G+2G (NR Preferred)',
            '5G+4G only',
            '4G+3G+2G (No 5G)',
            '4G Only',
            '3G Only',
            '2G Only'
        ])
        top_layout.addWidget(self.cmb_mode)
        top_layout.addWidget(QLabel('SIM:'))
        self.cmb_sim = QComboBox()
        self.cmb_sim.addItems(['SIM1', 'SIM2'])
        top_layout.addWidget(self.cmb_sim)
        self.btn_apply_mode = QPushButton('Apply Network Mode')
        top_layout.addWidget(self.btn_apply_mode)
        top_layout.addStretch()
        layout.addLayout(top_layout)
        
        nr_group = QGroupBox('NR Control')
        nr_layout = QHBoxLayout(nr_group)
        self.btn_nr = ToggleButton('5G NR')
        self.btn_endc = ToggleButton('EN-DC')
        self.btn_sa = ToggleButton('SA')
        self.btn_nsa = ToggleButton('NSA')
        nr_layout.addWidget(self.btn_nr)
        nr_layout.addWidget(self.btn_endc)
        nr_layout.addWidget(self.btn_sa)
        nr_layout.addWidget(self.btn_nsa)
        layout.addWidget(nr_group)
        
        bands_group = QGroupBox('LTE/NR Bands')
        bands_layout = QGridLayout(bands_group)
        self.cb_b1 = QCheckBox('B1 (2100)')
        self.cb_b3 = QCheckBox('B3 (1800)')
        self.cb_b5 = QCheckBox('B5 (850)')
        self.cb_b8 = QCheckBox('B8 (900)')
        self.cb_b28 = QCheckBox('B28 (700)')
        self.cb_b40 = QCheckBox('B40 (2300)')
        self.cb_b41 = QCheckBox('B41 (2500)')
        self.cb_n41 = QCheckBox('N41')
        self.cb_n78 = QCheckBox('N78')
        
        bands_layout.addWidget(self.cb_b1, 0, 0)
        bands_layout.addWidget(self.cb_b3, 0, 1)
        bands_layout.addWidget(self.cb_b5, 0, 2)
        bands_layout.addWidget(self.cb_b8, 1, 0)
        bands_layout.addWidget(self.cb_b28, 1, 1)
        bands_layout.addWidget(self.cb_b40, 1, 2)
        bands_layout.addWidget(self.cb_b41, 2, 0)
        bands_layout.addWidget(self.cb_n41, 2, 1)
        bands_layout.addWidget(self.cb_n78, 2, 2)
        
        btn_layout = QHBoxLayout()
        self.btn_all_on = QPushButton('All On')
        self.btn_all_off = QPushButton('All Off')
        self.btn_jio = QPushButton('Jio Preferred (B3+B40+B41)')
        btn_layout.addWidget(self.btn_all_on)
        btn_layout.addWidget(self.btn_all_off)
        btn_layout.addWidget(self.btn_jio)
        btn_layout.addStretch()
        bands_layout.addLayout(btn_layout, 3, 0, 1, 3)
        layout.addWidget(bands_group)
        
        status_group = QGroupBox('Status')
        status_layout = QVBoxLayout(status_group)
        self.btn_read_band = QPushButton('Read Current Band Status')
        self.txt_band = QPlainTextEdit()
        status_layout.addWidget(self.btn_read_band)
        status_layout.addWidget(self.txt_band)
        layout.addWidget(status_group)

class IMSTab(QWidget):
    def __init__(self, backend, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = backend
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        toggles_group = QGroupBox('IMS Toggles')
        toggles_layout = QGridLayout(toggles_group)
        self.btn_volte = ToggleButton('VoLTE')
        self.btn_vowifi = ToggleButton('VoWiFi')
        self.btn_vilte = ToggleButton('ViLTE')
        self.btn_vonr = ToggleButton('VoNR')
        toggles_layout.addWidget(self.btn_volte, 0, 0)
        toggles_layout.addWidget(self.btn_vowifi, 0, 1)
        toggles_layout.addWidget(self.btn_vilte, 1, 0)
        toggles_layout.addWidget(self.btn_vonr, 1, 1)
        layout.addWidget(toggles_group)
        
        wfc_group = QGroupBox('WFC Mode')
        wfc_layout = QHBoxLayout(wfc_group)
        self.cmb_wfc = QComboBox()
        self.cmb_wfc.addItems([
            'WiFi Preferred',
            'Cellular Preferred',
            'WiFi Only',
            'Cellular Only'
        ])
        wfc_layout.addWidget(QLabel('Mode:'))
        wfc_layout.addWidget(self.cmb_wfc)
        wfc_layout.addStretch()
        layout.addWidget(wfc_group)
        
        status_group = QGroupBox('IMS Status Dump')
        status_layout = QVBoxLayout(status_group)
        self.btn_refresh = QPushButton('Refresh Status')
        self.txt_status = QPlainTextEdit()
        status_layout.addWidget(self.btn_refresh)
        status_layout.addWidget(self.txt_status)
        layout.addWidget(status_group)
        
        info = QLabel("Information:\nVoLTE = Voice over LTE\nVoWiFi = Voice over WiFi\nViLTE = Video over LTE\nVoNR = Voice over NR (5G)")
        layout.addWidget(info)

class NetworkTab(QWidget):
    def __init__(self, backend, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = backend
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        top_group = QGroupBox('General')
        top_layout = QHBoxLayout(top_group)
        self.btn_airplane = ToggleButton('Airplane Mode')
        self.btn_roam1 = ToggleButton('Data Roaming SIM1')
        self.btn_roam2 = ToggleButton('Data Roaming SIM2')
        top_layout.addWidget(self.btn_airplane)
        top_layout.addWidget(self.btn_roam1)
        top_layout.addWidget(self.btn_roam2)
        top_layout.addStretch()
        layout.addWidget(top_group)
        
        dns_group = QGroupBox('DNS Configuration')
        dns_layout = QHBoxLayout(dns_group)
        self.txt_dns1 = QLineEdit()
        self.txt_dns1.setPlaceholderText('DNS 1')
        self.txt_dns2 = QLineEdit()
        self.txt_dns2.setPlaceholderText('DNS 2')
        self.cmb_dns = QComboBox()
        self.cmb_dns.addItems(['Custom', 'Google', 'Cloudflare', 'OpenDNS', 'Jio'])
        self.btn_apply_dns = QPushButton('Apply DNS')
        dns_layout.addWidget(self.cmb_dns)
        dns_layout.addWidget(self.txt_dns1)
        dns_layout.addWidget(self.txt_dns2)
        dns_layout.addWidget(self.btn_apply_dns)
        layout.addWidget(dns_group)
        
        ifaces_group = QGroupBox('Interfaces')
        ifaces_layout = QVBoxLayout(ifaces_group)
        self.tbl_ifaces = QTableWidget(0, 5)
        self.tbl_ifaces.setHorizontalHeaderLabels(['Interface', 'State', 'IP', 'RX', 'TX'])
        self.tbl_ifaces.horizontalHeader().setStretchLastSection(True)
        ifaces_layout.addWidget(self.tbl_ifaces)
        layout.addWidget(ifaces_group)
        
        bw_group = QGroupBox('Bandwidth Usage')
        bw_layout = QVBoxLayout(bw_group)
        self.btn_refresh_bw = QPushButton('Refresh Bandwidth')
        self.txt_bw = QPlainTextEdit()
        bw_layout.addWidget(self.btn_refresh_bw)
        bw_layout.addWidget(self.txt_bw)
        layout.addWidget(bw_group)
        
        tools_group = QGroupBox('Tools')
        tools_layout = QHBoxLayout(tools_group)
        self.txt_host = QLineEdit()
        self.txt_host.setPlaceholderText('Host or IP')
        self.btn_ping = QPushButton('Ping')
        self.btn_traceroute = QPushButton('Traceroute')
        tools_layout.addWidget(self.txt_host)
        tools_layout.addWidget(self.btn_ping)
        tools_layout.addWidget(self.btn_traceroute)
        
        tools_out_layout = QVBoxLayout()
        tools_out_layout.addLayout(tools_layout)
        self.txt_tools = QPlainTextEdit()
        tools_out_layout.addWidget(self.txt_tools)
        tools_group.setLayout(tools_out_layout)
        
        layout.addWidget(tools_group)

class WifiManagerTab(QWidget):
    def __init__(self, backend, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = backend
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        header = QHBoxLayout()
        self.btn_wifi = ToggleButton('WiFi')
        self.lbl_status = QLabel('Status: Unknown')
        self.btn_refresh = QPushButton('Refresh')
        header.addWidget(self.btn_wifi)
        header.addWidget(self.lbl_status)
        header.addStretch()
        header.addWidget(self.btn_refresh)
        layout.addLayout(header)
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        info_group = QGroupBox('Connection Info')
        info_form = QFormLayout(info_group)
        self.lbl_ssid = QLabel('-')
        self.lbl_bssid = QLabel('-')
        self.lbl_rssi = QLabel('-')
        self.lbl_freq = QLabel('-')
        self.lbl_speed = QLabel('-')
        self.lbl_band = QLabel('-')
        self.lbl_ip = QLabel('-')
        self.lbl_cc = QLabel('-')
        info_form.addRow('SSID:', self.lbl_ssid)
        info_form.addRow('BSSID:', self.lbl_bssid)
        info_form.addRow('RSSI:', self.lbl_rssi)
        info_form.addRow('Frequency:', self.lbl_freq)
        info_form.addRow('Speed:', self.lbl_speed)
        info_form.addRow('Band:', self.lbl_band)
        info_form.addRow('IP Address:', self.lbl_ip)
        info_form.addRow('Country Code:', self.lbl_cc)
        left_layout.addWidget(info_group)
        
        saved_group = QGroupBox('Saved Networks')
        saved_layout = QVBoxLayout(saved_group)
        self.list_saved = QListWidget()
        saved_layout.addWidget(self.list_saved)
        left_layout.addWidget(saved_group)
        
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        scan_group = QGroupBox('Scan Results')
        scan_layout = QVBoxLayout(scan_group)
        self.tbl_scan = QTableWidget(0, 4)
        self.tbl_scan.setHorizontalHeaderLabels(['SSID', 'Signal', 'Security', 'Frequency'])
        scan_layout.addWidget(self.tbl_scan)
        self.btn_scan = QPushButton('Scan Networks')
        scan_layout.addWidget(self.btn_scan)
        right_layout.addWidget(scan_group)
        
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        layout.addWidget(splitter)

class HotspotTab(QWidget):
    def __init__(self, backend, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = backend
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        self.btn_hotspot = ToggleButton('Hotspot')
        left_layout.addWidget(self.btn_hotspot)
        
        config_group = QGroupBox('Configuration')
        config_form = QFormLayout(config_group)
        self.txt_ssid = QLineEdit()
        self.txt_pass = QLineEdit()
        self.txt_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.chk_show = QCheckBox('Show')
        self.chk_show.stateChanged.connect(lambda s: self.txt_pass.setEchoMode(QLineEdit.EchoMode.Normal if s else QLineEdit.EchoMode.Password))
        pass_layout = QHBoxLayout()
        pass_layout.addWidget(self.txt_pass)
        pass_layout.addWidget(self.chk_show)
        
        self.cmb_sec = QComboBox()
        self.cmb_sec.addItems(['WPA2_PSK', 'WPA3_SAE', 'OPEN'])
        self.cmb_band = QComboBox()
        self.cmb_band.addItems(['2.4 GHz', '5 GHz', 'Dual'])
        self.spin_chan = QSpinBox()
        self.spin_chan.setRange(0, 165)
        self.spin_max = QSpinBox()
        self.spin_max.setRange(1, 10)
        self.chk_hidden = QCheckBox('Hidden SSID')
        
        config_form.addRow('SSID:', self.txt_ssid)
        config_form.addRow('Password:', pass_layout)
        config_form.addRow('Security:', self.cmb_sec)
        config_form.addRow('Band:', self.cmb_band)
        config_form.addRow('Channel:', self.spin_chan)
        config_form.addRow('Max Clients:', self.spin_max)
        config_form.addRow('', self.chk_hidden)
        
        self.btn_apply = QPushButton('Apply Configuration')
        left_layout.addWidget(config_group)
        left_layout.addWidget(self.btn_apply)
        left_layout.addStretch()
        
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        clients_group = QGroupBox('Connected Clients')
        clients_layout = QVBoxLayout(clients_group)
        
        header = QHBoxLayout()
        self.chk_auto = QCheckBox('Auto-refresh')
        self.lbl_share = QLabel('Share Info: --')
        header.addWidget(self.chk_auto)
        header.addStretch()
        header.addWidget(self.lbl_share)
        clients_layout.addLayout(header)
        
        self.tbl_clients = QTableWidget(0, 4)
        self.tbl_clients.setHorizontalHeaderLabels(['IP', 'MAC', 'Hostname', 'Action'])
        clients_layout.addWidget(self.tbl_clients)
        
        right_layout.addWidget(clients_group)
        
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        layout.addWidget(splitter)
        
    def block_client(self, mac: str):
        pass

class RouterTab(QWidget):
    def __init__(self, backend, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = backend
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        
        # Tethering Tab
        tether_tab = QWidget()
        tether_layout = QVBoxLayout(tether_tab)
        
        toggles_group = QGroupBox('Interfaces')
        toggles_layout = QHBoxLayout(toggles_group)
        self.btn_usb = ToggleButton('USB Tethering')
        self.btn_bt = ToggleButton('Bluetooth Tethering')
        self.btn_eth = ToggleButton('Ethernet Tethering')
        toggles_layout.addWidget(self.btn_usb)
        toggles_layout.addWidget(self.btn_bt)
        toggles_layout.addWidget(self.btn_eth)
        tether_layout.addWidget(toggles_group)
        
        nat_group = QGroupBox('NAT Setup')
        nat_layout = QFormLayout(nat_group)
        self.btn_ip_fwd = ToggleButton('IP Forwarding')
        self.cmb_in = QComboBox()
        self.cmb_out = QComboBox()
        self.btn_setup_nat = QPushButton('Setup NAT')
        nat_layout.addRow('Forwarding:', self.btn_ip_fwd)
        nat_layout.addRow('In Interface:', self.cmb_in)
        nat_layout.addRow('Out Interface:', self.cmb_out)
        nat_layout.addRow('', self.btn_setup_nat)
        tether_layout.addWidget(nat_group)
        tether_layout.addStretch()
        tabs.addTab(tether_tab, 'Tethering')
        
        # Firewall Tab
        fw_tab = QWidget()
        fw_layout = QVBoxLayout(fw_tab)
        
        add_group = QGroupBox('Add Rule')
        add_layout = QFormLayout(add_group)
        self.txt_chain = QLineEdit('INPUT')
        self.txt_proto = QLineEdit()
        self.txt_src = QLineEdit()
        self.txt_dst = QLineEdit()
        self.txt_in_if = QLineEdit()
        self.txt_out_if = QLineEdit()
        self.txt_action = QLineEdit('DROP')
        self.btn_add_rule = QPushButton('Add Rule')
        add_layout.addRow('Chain:', self.txt_chain)
        add_layout.addRow('Proto:', self.txt_proto)
        add_layout.addRow('Source:', self.txt_src)
        add_layout.addRow('Dest:', self.txt_dst)
        add_layout.addRow('In Iface:', self.txt_in_if)
        add_layout.addRow('Out Iface:', self.txt_out_if)
        add_layout.addRow('Action:', self.txt_action)
        add_layout.addRow('', self.btn_add_rule)
        fw_layout.addWidget(add_group)
        
        iptables_group = QGroupBox('Iptables Viewer')
        iptables_layout = QVBoxLayout(iptables_group)
        btn_layout = QHBoxLayout()
        self.btn_filter = QPushButton('Filter')
        self.btn_nat = QPushButton('NAT')
        self.btn_mangle = QPushButton('Mangle')
        btn_layout.addWidget(self.btn_filter)
        btn_layout.addWidget(self.btn_nat)
        btn_layout.addWidget(self.btn_mangle)
        iptables_layout.addLayout(btn_layout)
        self.txt_iptables = QPlainTextEdit()
        iptables_layout.addWidget(self.txt_iptables)
        fw_layout.addWidget(iptables_group)
        
        block_group = QGroupBox('Quick Block IP')
        block_layout = QHBoxLayout(block_group)
        self.txt_block_ip = QLineEdit()
        self.btn_block = QPushButton('Block IP')
        block_layout.addWidget(self.txt_block_ip)
        block_layout.addWidget(self.btn_block)
        fw_layout.addWidget(block_group)
        
        tabs.addTab(fw_tab, 'Firewall')
        
        # Commands Tab
        cmd_tab = QWidget()
        cmd_layout = QVBoxLayout(cmd_tab)
        
        ipt_group = QGroupBox('Custom iptables command')
        ipt_layout = QHBoxLayout(ipt_group)
        self.txt_ipt_cmd = QLineEdit()
        self.btn_run_ipt = QPushButton('Run')
        ipt_layout.addWidget(self.txt_ipt_cmd)
        ipt_layout.addWidget(self.btn_run_ipt)
        cmd_layout.addWidget(ipt_group)
        
        ip_group = QGroupBox('Custom ip command')
        ip_layout = QHBoxLayout(ip_group)
        self.txt_ip_cmd = QLineEdit()
        self.btn_run_ip = QPushButton('Run')
        ip_layout.addWidget(self.txt_ip_cmd)
        ip_layout.addWidget(self.btn_run_ip)
        cmd_layout.addWidget(ip_group)
        
        out_group = QGroupBox('Output')
        out_layout = QVBoxLayout(out_group)
        self.txt_cmd_out = QPlainTextEdit()
        out_layout.addWidget(self.txt_cmd_out)
        cmd_layout.addWidget(out_group)
        
        tabs.addTab(cmd_tab, 'Commands')
        
        layout.addWidget(tabs)

class AdvancedTab(QWidget):
    def __init__(self, backend, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = backend
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        
        # AT Shell Tab
        at_tab = QWidget()
        at_layout = QVBoxLayout(at_tab)
        
        quick_at = QGroupBox('Quick AT Commands')
        quick_at_layout = QGridLayout(quick_at)
        at_cmds = ['AT+DEVCONINFO', 'AT+CLAC', 'AT+CFUN?', 'AT+COPS?', 'AT+CSQ', 'AT+CREG?']
        for i, cmd in enumerate(at_cmds):
            btn = QPushButton(cmd)
            quick_at_layout.addWidget(btn, i // 3, i % 3)
        at_layout.addWidget(quick_at)
        
        input_layout = QHBoxLayout()
        self.txt_at_input = QLineEdit()
        self.btn_at_run = QPushButton('Send')
        input_layout.addWidget(self.txt_at_input)
        input_layout.addWidget(self.btn_at_run)
        at_layout.addLayout(input_layout)
        
        self.txt_at_out = QPlainTextEdit()
        at_layout.addWidget(self.txt_at_out)
        tabs.addTab(at_tab, 'AT Shell')
        
        # System Tab
        sys_tab = QWidget()
        sys_layout = QVBoxLayout(sys_tab)
        
        quick_sys = QGroupBox('Quick Shell Commands')
        quick_sys_layout = QGridLayout(quick_sys)
        sys_cmds = [
            'getprop', 'dumpsys phone', 'dumpsys ims',
            'dumpsys carrier_config', 'dumpsys tethering', 'dumpsys connectivity',
            'dumpsys wifi', 'dumpsys ethernet', 'iptables -L',
            'ip routes', '/proc/net/dev', 'lsmod'
        ]
        for i, cmd in enumerate(sys_cmds):
            btn = QPushButton(cmd)
            quick_sys_layout.addWidget(btn, i // 3, i % 3)
        sys_layout.addWidget(quick_sys)
        
        sys_input_layout = QHBoxLayout()
        self.txt_sys_input = QLineEdit()
        self.btn_sys_run = QPushButton('Run')
        sys_input_layout.addWidget(self.txt_sys_input)
        sys_input_layout.addWidget(self.btn_sys_run)
        sys_layout.addLayout(sys_input_layout)
        
        self.txt_sys_out = QPlainTextEdit()
        sys_layout.addWidget(self.txt_sys_out)
        tabs.addTab(sys_tab, 'System')
        
        # Properties Tab
        prop_tab = QWidget()
        prop_layout = QVBoxLayout(prop_tab)
        
        prop_group = QGroupBox('Modem Properties')
        prop_inner_layout = QVBoxLayout(prop_group)
        self.tbl_props = QTableWidget(12, 2)
        self.tbl_props.setHorizontalHeaderLabels(['Property', 'Value'])
        self.tbl_props.horizontalHeader().setStretchLastSection(True)
        props = [
            'persist.vendor.radio.volte_enabled', 'wfc_enabled', 'vilte_enabled',
            'vonr_enabled', 'endc_enabled', 'nr.enabled', 'rat_priority',
            'force_nr', 'force_lte_ca', 'lte_ca_enabled', 'nr_sa_mode', 'nr_nsa_mode'
        ]
        for i, p in enumerate(props):
            self.tbl_props.setItem(i, 0, QTableWidgetItem(p))
            self.tbl_props.setItem(i, 1, QTableWidgetItem(''))
        prop_inner_layout.addWidget(self.tbl_props)
        
        btn_layout = QHBoxLayout()
        self.btn_load_props = QPushButton('Load')
        self.btn_apply_props = QPushButton('Apply')
        btn_layout.addWidget(self.btn_load_props)
        btn_layout.addWidget(self.btn_apply_props)
        prop_inner_layout.addLayout(btn_layout)
        
        prop_layout.addWidget(prop_group)
        tabs.addTab(prop_tab, 'Properties')
        
        layout.addWidget(tabs)

class ConnectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Connect Device')
        self.serial = ''
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        form = QFormLayout()
        self.txt_serial = QLineEdit('192.0.0.4:5555')
        form.addRow('Serial / IP:PORT', self.txt_serial)
        layout.addLayout(form)
        
        quick_layout = QHBoxLayout()
        self.btn_usb = QPushButton('USB Auto')
        self.btn_wifi1 = QPushButton('WiFi 192.0.0.4:5555')
        self.btn_wifi2 = QPushButton('WiFi Ethernet 10.46.18.101:5555')
        quick_layout.addWidget(self.btn_usb)
        quick_layout.addWidget(self.btn_wifi1)
        quick_layout.addWidget(self.btn_wifi2)
        layout.addLayout(quick_layout)
        
        self.btn_usb.clicked.connect(lambda: self.txt_serial.setText(''))
        self.btn_wifi1.clicked.connect(lambda: self.txt_serial.setText('192.0.0.4:5555'))
        self.btn_wifi2.clicked.connect(lambda: self.txt_serial.setText('10.46.18.101:5555'))
        
        self.lbl_status = QLabel('')
        layout.addWidget(self.lbl_status)
        
        btn_layout = QHBoxLayout()
        self.btn_ok = QPushButton('Connect')
        self.btn_cancel = QPushButton('Cancel')
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)
        
        self.btn_ok.clicked.connect(self.try_connect)
        self.btn_cancel.clicked.connect(self.reject)
        
    def try_connect(self):
        val = self.txt_serial.text().strip()
        self.lbl_status.setText('Connecting...')
        QApplication.processEvents()
        
        if ':' in val:
            subprocess.run([ADB, 'connect', val], capture_output=True)
            self.serial = val
            self.accept()
        else:
            res = subprocess.run([ADB, 'devices'], capture_output=True, text=True)
            lines = res.stdout.strip().splitlines()[1:]
            for line in lines:
                if 'device' in line and not 'offline' in line:
                    self.serial = line.split('\t')[0]
                    self.accept()
                    return
            self.lbl_status.setText('No USB devices found')
            
    def get_serial(self) -> str:
        return self.serial

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('🌐 Galaxy Network Master — SM-M326B')
        self.setMinimumSize(1100, 750)
        self.backend = None
        
        self.init_ui()
        
        # Show connect dialog shortly after startup
        QTimer.singleShot(500, self.show_connect_dialog)
        
    def init_ui(self):
        # Header
        header = QWidget()
        header.setFixedHeight(50)
        header.setStyleSheet(f'background-color: {DARK_PANEL}; border-bottom: 1px solid {DARK_CARD};')
        h_layout = QHBoxLayout(header)
        
        title = QLabel('Galaxy Network Master')
        title.setProperty('class', 'header')
        self.lbl_dev_info = QLabel('Device: Not Connected')
        self.lbl_conn = QLabel('Status: Disconnected')
        self.btn_connect = QPushButton('Connect')
        self.btn_disconnect = QPushButton('Disconnect')
        
        h_layout.addWidget(title)
        h_layout.addStretch()
        h_layout.addWidget(self.lbl_dev_info)
        h_layout.addSpacing(20)
        h_layout.addWidget(self.lbl_conn)
        h_layout.addSpacing(20)
        h_layout.addWidget(self.btn_connect)
        h_layout.addWidget(self.btn_disconnect)
        
        self.btn_connect.clicked.connect(self.show_connect_dialog)
        self.btn_disconnect.clicked.connect(self.disconnect_device)
        
        # Main Layout
        central = QWidget()
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(header)
        
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.West)
        main_layout.addWidget(self.tabs)
        
        self.setCentralWidget(central)
        
        # Menu
        menubar = self.menuBar()
        file_menu = menubar.addMenu('File')
        conn_action = file_menu.addAction('Connect')
        conn_action.triggered.connect(self.show_connect_dialog)
        exit_action = file_menu.addAction('Exit')
        exit_action.triggered.connect(self.close)
        
        help_menu = menubar.addMenu('Help')
        about_action = help_menu.addAction('About')
        about_action.triggered.connect(lambda: QMessageBox.about(self, 'About', 'Galaxy Network Master for SM-M326B'))
        
    def show_connect_dialog(self):
        dlg = ConnectDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            serial = dlg.get_serial()
            if serial:
                self._init_backends(serial)
                
    def disconnect_device(self):
        self.backend = None
        self.tabs.clear()
        self.lbl_dev_info.setText('Device: Not Connected')
        self.lbl_conn.setText('Status: Disconnected')
        
    def _init_backends(self, serial: str):
        self.backend = NetworkBackend(serial)
        
        self.lbl_dev_info.setText(f'Device: {serial}')
        self.lbl_conn.setText('Status: Connected')
        self.lbl_conn.setStyleSheet(f'color: {SUCCESS}; font-weight: bold;')
        
        self.tabs.clear()
        
        # Re-build tabs
        self.tab_modem = ModemStatusTab(self.backend)
        self.tab_bands = BandControlTab(self.backend)
        self.tab_ims = IMSTab(self.backend)
        self.tab_network = NetworkTab(self.backend)
        self.tab_wifi = WifiManagerTab(self.backend)
        self.tab_hotspot = HotspotTab(self.backend)
        self.tab_router = RouterTab(self.backend)
        self.tab_adv = AdvancedTab(self.backend)
        
        self.tabs.addTab(self.tab_modem, '📡\nModem')
        self.tabs.addTab(self.tab_bands, '📶\nBands')
        self.tabs.addTab(self.tab_ims, '📞\nIMS')
        self.tabs.addTab(self.tab_network, '🌍\nNetwork')
        self.tabs.addTab(self.tab_wifi, '📡\nWiFi')
        self.tabs.addTab(self.tab_hotspot, '🔥\nHotspot')
        self.tabs.addTab(self.tab_router, '🌐\nRouter')
        self.tabs.addTab(self.tab_adv, '🔧\nAdvanced')

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(STYLESHEET)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
