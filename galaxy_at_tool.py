"""
Script used to expose and issue AT commands on Samsung Galaxy devices.
Originally by Alwin Peppels — fixed for Python 3 by AI assistant.
Tested on: Samsung Galaxy M32 5G (COM6, Windows)
"""
import os
import sys
import serial
import serial.tools.list_ports
from time import sleep

DEBUG = False

SERIAL_PORT = "COM6"
GALAXY_ID_VENDOR = 0x04e8
GALAXY_ID_PRODUCT = 0x6860

"""Identifiers for USIM EFs in hex, along with the names
and locations of the fields returned in 1-indexed bytes.
This matches how they are noted in the ETSI USIM specification"""
EF_DICT = {
    "IMSI": [
        0x6f07,
        {
            "length": [1, 1],
            "IMSI": [2, 9]
        }
    ],
    "GSM Ciphering key Kc": [
        0x6f20,
        {
            "Kc": [1, 8],
            "sequence number": [9, 9]
        }
    ],
    "Ciphering and Integrity keys": [
        0x6f08,
        {
            "KSI": [1, 1],
            "CK": [2, 17],
            "IK": [18, 33]
        }
    ],
    "Ciphering and Integrity Keys for Packet Switched domain": [
        0x6f09,
        {
            "KSIPS": [1, 1],
            "CKPS": [2, 17],
            "IKPS": [18, 33]
        }
    ],
    "TMSI, LAI, RFU and Location update status": [
        0x6f7e,
        {
            "TMSI": [1, 4],
            "LAI": [5, 9],
            "RFU": [10, 10],
            "LUS": [11, 11]
        }
    ],
    "KcGPRS": [
        0x6f52,
        {
            "KcGPRS": [1, 8],
            "sequence number": [9, 9]
        }
    ],
    "PTMSI, PTMSI Signature Value, RAI and RAUS": [
        0x6f73,
        {
            "PTMSI": [1, 4],
            "PTMSI signature": [5, 7],
            "Routing Area Information": [8, 13],
            "Routing Area Update Status": [14, 14],
        }
    ]
}

DOWNLOAD_MODE = "+FUS?"

# Read template for the restricted SIM Access AT command to query EFs
RSM_TEMPLATE = "+CRSM=176,{},0,0,0"

# AT command to read up to 250 values out of the SIM phone book
PB_READ = "+CPBR=1,250"

# Vendor-specific AT command to retrieve Android device info
DEVINFO = "+DEVCONINFO"

# AT command to return error descriptions instead of codes
VERBOSE_ERROR = "+CMEE=2"

# AT command to change the SMS Center number
GET_SMSC = "+CSCA?"
SET_SMSC = "+CSCA=\"telephone number\""

# AT command to request IMSI
GET_IMSI = "+CIMI?"

"""AT command to set unconditional forwarding
digit 1 : 0=unconditional, 1=busy, 4=all
digit 2 : 2=read, 3=set, 4=erase"""
GET_FWD_CONF = "+CCFC=4,2"
FORWARD_UNCONDITIONAL = "+CCFC=0,3,\"telephone number\""

dots = 0


def wait_print(text):
    global dots
    i = dots % 4
    sys.stdout.write("\r{}{}{}".format(text, "." * i, " " * (5 - i)))
    sys.stdout.flush()
    dots += 1
    sleep(0.5)


def list_available_ports():
    """Return a list of available COM ports."""
    ports = serial.tools.list_ports.comports()
    return [(p.device, p.description) for p in ports]


def write_at_cmd(port, cmd, maxlines=5, timeout=0.5):
    """Send an AT command to the serial port and return the response."""
    at_cmdline = "AT{}\r\n".format(cmd)

    if DEBUG:
        print(at_cmdline.strip())

    with serial.Serial(port, 115200, timeout=timeout) as usbserial:
        usbserial.write(at_cmdline.encode("ascii"))

        res = ""

        for _ in range(maxlines):
            try:
                recv = usbserial.readline().decode(
                    "utf-8", errors="replace"
                )
                res += recv

                if "OK" in recv or "ERROR" in recv:
                    break

            except Exception:
                pass

        if DEBUG:
            print(res)

        return res.strip()


def strip_cmd(text):
    """For parsing, we don't need the command echoed back.
    You can disable this with ATE0 but it's a handy check to prevent
    mixing up the response to the command with other output.
    Restore any colons in the data that we also might split on."""
    return ":".join(text.split(":")[1:])


def wait_at_cmd(port):
    """Send the basic 'AT' command until the port responds with 'OK'.
    Return False if there is an error sending anything."""
    res = ""
    err = 0
    while "OK" not in res:
        wait_print("Pinging AT cmd, wait 30s and unlock phone to proceed")
        try:
            res = write_at_cmd(port, "", maxlines=5, timeout=1.0)
        except Exception as e:
            err += 1
            if DEBUG:
                print(e)
            sleep(1)
            if err >= 9:
                print("ERROR: connection to serial device lost")
                return False
    print("\tAT returned OK")
    return True


def send_crsm(port, field):
    """Send a restricted SIM access command and return the response line."""
    res = ""
    while "+CRSM" not in res:
        res = write_at_cmd(port, RSM_TEMPLATE.format(field), timeout=0.1)
    return [line for line in res.split("\n") if "+CRSM" in line][0]


def dump_phonebook(port=SERIAL_PORT):
    """Read and format the SIM phonebook."""
    pb_str = write_at_cmd(port, PB_READ, maxlines=250, timeout=2)
    formatted = ""
    for line in pb_str.split("\n"):
        if not line.strip() or "+CPBR" not in line:
            continue
        # phonebook entry fields
        f = strip_cmd(line).split(",")
        # remove quotes around responses
        f = [s.replace('"', '') for s in f]
        numtype = int(f[2])
        if numtype == 129:
            numtype = "Natnl."
        if numtype == 145:
            numtype = "Intl."
        if numtype == 0:
            numtype = "Null."
        phonenum = f[1] + " " * (15 - len(f[1]))
        numtype_str = str(numtype) + " " * (5 - len(str(numtype)))
        formatted += "Index:{}\tNumber:{}\tType:{}\tName:{}\n".format(
            f[0], phonenum, numtype_str, f[3]
        )
    return formatted if formatted else "(No phonebook entries found)"


def dump_devconinfo(port=SERIAL_PORT):
    """Vendor-specific command. Unlike the rest, it gets returned
    in the format of KEY(VALUE);KEY(VALUE)"""
    formatted = ""
    devconinfo = write_at_cmd(port, DEVINFO, timeout=8)
    devconinfo = strip_cmd(devconinfo)
    devconinfo = devconinfo.split(";")
    for i in devconinfo:
        if not len(i.strip()):
            continue
        i = i.split("(")
        name = i[0].strip()
        val = i[1].replace(")", "").split("\n")[0]
        formatted += "\n{}\t\t{}".format(name, val)
    return formatted if formatted else "(No device info returned)"


def dump_iccid(port=SERIAL_PORT):
    """Read and format the ICCID from SIM."""
    formatted = ""
    chunks = []
    name = "ICCID"
    iccid = send_crsm(port, 0x2fe2).split('"')[1]
    for i in range(0, len(iccid), 2):
        chunks.append(iccid[i:i+2])
    formatted += "{}{}\t{}\n".format(name, " " * (30 - len(name)), " ".join(chunks))
    formatted += "{}".format(" ".join([chunk[::-1] for chunk in chunks]))
    return formatted


def dump_network_info(port=SERIAL_PORT):
    """Dump USIM files with the CRSM command."""
    formatted = ""
    for file_name, ident in EF_DICT.items():
        formatted += "Dumping {}\n".format(file_name)
        res = send_crsm(port, ident[0]).split('"')[1]
        split = ident[1]
        for name, offsets in split.items():
            formatted += "{} {}\t".format(name, " " * (30 - len(name)))
            octets = []
            for byte in range(offsets[0] - 1, offsets[1]):
                octets.append(res[byte * 2:(byte + 1) * 2])
            formatted += " ".join(octets)
            if name == "IMSI":
                formatted += '\n'
                formatted += " ".join([
                    octets[0][1],
                    octets[0][0] + octets[1][::-1],
                    octets[2][::-1]]
                )
                formatted += ''.join([o[::-1] for o in octets[3:]])
            if name == "LAI":
                formatted += '\n'
                formatted += " ".join([
                    octets[0][::-1] + octets[1][1],
                    octets[2][::-1] + octets[1][0],
                    octets[3][::-1] + octets[4][::-1]
                ])
            formatted += '\n'
        formatted += '\n'
    return formatted


def main():
    port = SERIAL_PORT

    if not wait_at_cmd(port):
        print("Unable to communicate with modem on {}".format(port))
        return

    print("\n##SUCCESS##")

    # Set error mode to text
    write_at_cmd(port, VERBOSE_ERROR, timeout=0.1)

    if len(sys.argv) > 1 and sys.argv[1] == '--shell':
        print("Entering AT shell mode. Type AT commands (without 'AT' prefix). Ctrl+C to exit.")
        while True:
            try:
                cmd = input("AT> ")
                print(write_at_cmd(port, cmd))
            except KeyboardInterrupt:
                break
        return

    print("\n\nDumping SIM info\n")
    print(dump_network_info(port))

    print("Dumping ICCID")
    print(dump_iccid(port))

    print("\n\nDumping device info")
    print(dump_devconinfo(port))

    print("\n\nDumping SIM phonebook")
    print(dump_phonebook(port))


if __name__ == "__main__":
    main()
