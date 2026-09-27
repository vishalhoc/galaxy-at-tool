import subprocess
import re
import time
from dataclasses import dataclass
from typing import List, Tuple, Optional

@dataclass
class SignalInfo:
    rssi: str
    rsrp: str
    rsrq: str
    sinr: str
    network_type: str
    operator: str
    plmn: str
    roaming: bool
    cell_id: str
    tac: str
    earfcn: str
    band: str

@dataclass
class ModemStatus:
    volte_enabled: bool
    vowifi_enabled: bool
    vilte_enabled: bool
    vonr_enabled: bool
    endc_enabled: bool
    nr_enabled: bool
    preferred_rat: str
    network_mode: str
    sim1_state: str
    sim2_state: str
    data_roaming: bool
    airplane_mode: bool
    nr_mode: str

class ModemBackend:
    def __init__(self, device_serial: str):
        self.device_serial = device_serial
        self.adb_path = r"C:\Users\visha\AppData\Local\Android\Sdk\platform-tools\adb.exe"

    def _adb(self, cmd: str, root: bool = False, timeout: int = 15) -> Tuple[str, str, int]:
        adb_cmd = [self.adb_path, "-s", self.device_serial, "shell"]
        if root:
            # Pass full command to su -c as single quoted string
            adb_cmd += ["su", "-c", cmd]
        else:
            # Pass full command as single argument to shell
            adb_cmd.append(cmd)

        try:
            result = subprocess.run(adb_cmd, capture_output=True, text=True, timeout=timeout)
            return result.stdout.strip(), result.stderr.strip(), result.returncode
        except subprocess.TimeoutExpired:
            return "", "Timeout", -1
        except Exception as e:
            return "", str(e), -1

    def _getprop(self, prop: str) -> str:
        stdout, _, _ = self._adb(f"getprop {prop}")
        return stdout

    def _setprop(self, prop: str, val: str) -> bool:
        _, _, rc = self._adb(f"setprop {prop} {val}", root=True)
        return rc == 0

    def get_device_info(self) -> dict:
        return {
            "model": self._getprop("ro.product.model"),
            "android": self._getprop("ro.build.version.release"),
            "baseband": self._getprop("gsm.version.baseband"),
            "ril": self._getprop("gsm.version.ril-impl"),
            "operator": self._getprop("gsm.operator.alpha"),
            "plmn": self._getprop("gsm.operator.numeric"),
            "network_type": self._getprop("gsm.network.type"),
            "nr_type": self._getprop("ril.nrnetworktype"),
            "lte_type": self._getprop("ril.ltenetworktype")
        }

    def get_signal_info(self) -> SignalInfo:
        info = SignalInfo(
            rssi=0, rsrp=0, rsrq=0, sinr=0.0,
            network_type='Unknown', operator='Unknown', plmn='',
            roaming=False, cell_id='', tac='', earfcn='', band=''
        )
        # Use ril.signal.param prop: format varies but typically rsrp is at index 4
        # e.g. "255;0;255;255;-91;23;-11" -> rsrp=-91, sinr=23, rsrq=-11
        raw = self._getprop('ril.signal.param')
        if raw:
            parts = raw.split(';')
            try:
                for i, p in enumerate(parts):
                    val = int(p) if p.lstrip('-').isdigit() else 255
                    if val != 255 and val != 0:
                        if -140 <= val <= -44:   info.rsrp = val
                        elif -20 <= val <= -3:   info.rsrq = val
            except Exception:
                pass
            # More direct: index 4 = rsrp, 5 = sinr, 6 = rsrq for Samsung MT6853
            if len(parts) >= 7:
                try: info.rsrp = int(parts[4])
                except: pass
                try: info.sinr = int(parts[5])
                except: pass
                try: info.rsrq = int(parts[6])
                except: pass

        # Also try dumpsys for RSSI
        out, _, _ = self._adb('dumpsys telephony.registry 2>/dev/null | grep -m1 "rssi="')
        rssi_m = re.search(r'rssi=(-?\d+)', out)
        if rssi_m:
            info.rssi = int(rssi_m.group(1))

        info.network_type = self._getprop('gsm.network.type').split(',')[0]
        info.operator = self._getprop('gsm.operator.alpha').split(',')[0]
        info.plmn = self._getprop('gsm.sim.operator.numeric')
        return info

    def get_modem_status(self) -> ModemStatus:
        sim_states = self._getprop('gsm.sim.state').split(',')
        sim1 = sim_states[0].strip() if len(sim_states) > 0 else 'Unknown'
        sim2 = sim_states[1].strip() if len(sim_states) > 1 else 'Absent'

        sa = self._getprop('persist.vendor.radio.nr_sa_mode') == '1'
        nsa = self._getprop('persist.vendor.radio.nr_nsa_mode') == '1'
        if sa and nsa:   nr_mode = 'SA+NSA'
        elif sa:         nr_mode = 'SA only'
        elif nsa:        nr_mode = 'NSA only'
        else:            nr_mode = 'Disabled'

        return ModemStatus(
            volte_enabled=self._getprop('persist.vendor.radio.volte_enabled') == '1',
            vowifi_enabled=self._getprop('persist.vendor.radio.wfc_enabled') == '1',
            vilte_enabled=self._getprop('persist.vendor.radio.vilte_enabled') == '1',
            vonr_enabled=self._getprop('persist.vendor.radio.vonr_enabled') == '1',
            endc_enabled=self._getprop('persist.vendor.radio.endc_enabled') == '1',
            nr_enabled=self._getprop('persist.vendor.radio.nr.enabled') == '1',
            preferred_rat=self._getprop('persist.vendor.radio.rat_priority'),
            network_mode=int((self._getprop('ro.telephony.default_network') or '26').split(',')[0]),
            sim1_state=sim1,
            sim2_state=sim2,
            data_roaming=self._getprop('persist.radio.data_roaming') == '1',
            airplane_mode=self._getprop('persist.radio.airplane_mode_on') == '1',
            nr_mode=nr_mode
        )

    def set_volte(self, enabled: bool) -> bool:
        val = "1" if enabled else "0"
        b1 = self._setprop("persist.vendor.radio.volte_enabled", val)
        b2 = self._setprop("persist.dbg.ims_volte_enable", val)
        b3 = self._setprop("persist.dbg.volte_avail_ovr", val)
        return b1 and b2 and b3

    def set_vowifi(self, enabled: bool) -> bool:
        val = "1" if enabled else "0"
        b1 = self._setprop("persist.vendor.radio.wfc_enabled", val)
        _, _, rc = self._adb(f"settings put global wifi_calling_enabled {val}", root=True)
        return b1 and rc == 0

    def set_vilte(self, enabled: bool) -> bool:
        return self._setprop("persist.vendor.radio.vilte_enabled", "1" if enabled else "0")

    def set_vonr(self, enabled: bool) -> bool:
        val = "1" if enabled else "0"
        b1 = self._setprop("persist.vendor.radio.vonr_enabled", val)
        b2 = self._setprop("persist.vendor.radio.vonr_setting_enabled", val)
        return b1 and b2

    def set_endc(self, enabled: bool) -> bool:
        return self._setprop("persist.vendor.radio.endc_enabled", "1" if enabled else "0")

    def set_nr_enabled(self, enabled: bool) -> bool:
        val = "1" if enabled else "0"
        b1 = self._setprop("persist.vendor.radio.nr.enabled", val)
        b2 = self._setprop("persist.vendor.radio.nr_mode", "SA" if enabled else "NSA")
        return b1 and b2

    def set_network_mode(self, mode: int, sim_slot: int = 0) -> bool:
        _, _, rc1 = self._adb(f"settings put global preferred_network_mode {mode}", root=True)
        _, _, rc2 = self._adb(f"service call phone 77 i32 {sim_slot} i32 {mode}", root=True)
        return rc1 == 0 and rc2 == 0

    def set_nr_mode(self, sa: bool, nsa: bool) -> bool:
        b1 = self._setprop("persist.vendor.radio.nr_sa_mode", "1" if sa else "0")
        b2 = self._setprop("persist.vendor.radio.nr_nsa_mode", "1" if nsa else "0")
        return b1 and b2

    def set_data_roaming(self, enabled: bool, sim_slot: int = 0) -> bool:
        val = "1" if enabled else "0"
        _, _, rc = self._adb(f"settings put global data_roaming {val}", root=True)
        return rc == 0

    def set_airplane_mode(self, enabled: bool) -> bool:
        val = "1" if enabled else "0"
        _, _, rc1 = self._adb(f"settings put global airplane_mode_on {val}", root=True)
        _, _, rc2 = self._adb(f"am broadcast -a android.intent.action.AIRPLANE_MODE --ez state {'true' if enabled else 'false'}", root=True)
        return rc1 == 0 and rc2 == 0

    def get_cell_info(self) -> str:
        stdout, _, _ = self._adb("dumpsys telephony.registry | grep mCellInfo | head -n 40", root=True)
        return stdout

    def get_imei(self) -> Tuple[str, str]:
        out1, _, _ = self._adb("service call iphonesubinfo 4 i32 0", root=True)
        out2, _, _ = self._adb("service call iphonesubinfo 4 i32 1", root=True)
        return out1, out2

    def get_phone_number(self) -> str:
        out, _, _ = self._adb("service call iphonesubinfo 14 i32 0", root=True)
        return out

    def send_at_command(self, cmd: str) -> str:
        out, _, _ = self._adb(f"am broadcast -a com.android.action.AT_COMMAND --es command '{cmd}'", root=True)
        return out

    def get_signal_raw(self) -> str:
        return self._getprop("ril.signal.param")

    def restart_ril(self) -> bool:
        b1 = self._setprop("ctl.restart", "ril-daemon")
        time.sleep(2)
        return b1

    def get_carrier_config(self) -> str:
        out, _, _ = self._adb("dumpsys carrier_config | head -n 80", root=True)
        return out

    def get_ims_status(self) -> str:
        out, _, _ = self._adb("dumpsys ims | head -n 60", root=True)
        return out

    def get_lte_bands_supported(self) -> List[int]:
        return [1, 3, 5, 8, 28, 40, 41]

    def get_nr_bands_supported(self) -> List[int]:
        return [41, 78]

    def get_current_bands(self) -> str:
        b1 = self._getprop("ril.bandList")
        b2 = self._getprop("ril.nrnetworktype")
        b3 = self._getprop("ril.ltenetworktype")
        b4 = self._getprop("gsm.network.type")
        return f"{b1} {b2} {b3} {b4}"
