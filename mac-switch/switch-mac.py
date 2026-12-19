#!/usr/bin/python3
"""Send the monitor and the Logitech mouse to the OTHER Mac.

Settings come from .env (see .env.example).
Needs: brew install m1ddc hidapi

  python3 switch-mac.py --check   look for the mouse, switch nothing
  python3 switch-mac.py --mouse   switch only the mouse
  python3 switch-mac.py           switch mouse and monitor
"""
import ctypes as C
import os
import subprocess
import sys
import time

import config

M1DDC = "/opt/homebrew/bin/m1ddc"
HIDAPI = os.environ.get("HIDAPI_LIB", "/opt/homebrew/lib/libhidapi.dylib")

LOGITECH = 0x046D
LONG_REPORT = 0x11        # 20-byte Logitech HID++ message
BLUETOOTH = 0xFF          # device index for a direct Bluetooth connection
CHANGE_HOST = 0x1814      # HID++ feature behind the Easy-Switch button
SOFTWARE_ID = 0x0A        # marks replies as ours


class Info(C.Structure):
    pass


Info._fields_ = [
    ("path", C.c_char_p), ("vendor", C.c_ushort), ("product", C.c_ushort),
    ("serial", C.c_wchar_p), ("release", C.c_ushort),
    ("maker", C.c_wchar_p), ("name", C.c_wchar_p),
    ("usage_page", C.c_ushort), ("usage", C.c_ushort),
    ("interface", C.c_int), ("next", C.POINTER(Info)),
]


def load_hidapi():
    lib = C.CDLL(HIDAPI)
    lib.hid_enumerate.restype = C.POINTER(Info)
    lib.hid_enumerate.argtypes = [C.c_ushort, C.c_ushort]
    lib.hid_free_enumeration.argtypes = [C.POINTER(Info)]
    lib.hid_open_path.restype = C.c_void_p
    lib.hid_open_path.argtypes = [C.c_char_p]
    lib.hid_write.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t]
    lib.hid_read_timeout.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t, C.c_int]
    lib.hid_close.argtypes = [C.c_void_p]
    lib.hid_init()
    try:
        # Share the mouse with macOS instead of seizing it.
        lib.hid_darwin_set_open_exclusive(0)
    except AttributeError:
        pass
    return lib


def message(feature, function, *params):
    data = [LONG_REPORT, BLUETOOTH, feature, function << 4 | SOFTWARE_ID, *params]
    return bytes(data).ljust(20, b"\0")


def find_change_host(lib, dev):
    """Ask the device where its Easy-Switch feature is. 0 means none."""
    ask = message(0x00, 0, CHANGE_HOST >> 8, CHANGE_HOST & 0xFF)
    if lib.hid_write(dev, ask, 20) < 0:
        return 0
    buf = C.create_string_buffer(64)
    deadline = time.monotonic() + 1
    while time.monotonic() < deadline:
        if lib.hid_read_timeout(dev, buf, 64, 200) < 5:
            continue
        reply = buf.raw
        if reply[0] == LONG_REPORT and reply[2] == 0 and reply[3] == SOFTWARE_ID:
            return reply[4]
    return 0


def switch_mouse(channel=None, check_only=False):
    lib = load_hidapi()
    devices = lib.hid_enumerate(LOGITECH, 0)
    found, item = {}, devices
    while item:
        info = item.contents
        name = info.name or "Logitech device"
        if info.usage_page >= 0xFF00 or "master" in name.lower():
            found[info.path] = name
        item = info.next
    lib.hid_free_enumeration(devices)

    for path, name in found.items():
        dev = lib.hid_open_path(path)
        if not dev:
            print(f"Could not open {name}: allow Input Monitoring for this app.")
            continue
        try:
            feature = find_change_host(lib, dev)
            if not feature:
                continue
            if check_only:
                print(f"OK: {name} can be switched.")
                return True
            sent = lib.hid_write(
                dev, message(feature, 1, channel - 1), 20)
            if sent > 0:
                print(f"{name} sent to channel {channel}.")
                return True
        finally:
            lib.hid_close(dev)
    print("No switchable Logitech mouse found over Bluetooth.")
    return False


def switch_monitor(value, lg_alt=False):
    control = "input-alt" if lg_alt else "input"
    result = subprocess.run([M1DDC, "set", control, str(value)])
    return result.returncode == 0


def main():
    args = sys.argv[1:]
    check = "--check" in args
    settings = {} if check else config.load()
    try:
        mouse_ok = switch_mouse(settings.get("other_mouse_channel"), check)
    except OSError as error:
        print(f"Mouse: {error}")
        mouse_ok = False
    if check or "--mouse" in args:
        sys.exit(0 if mouse_ok else 1)
    # The monitor still switches if the mouse could not be reached.
    monitor_ok = switch_monitor(settings["other_input"], settings["lg_alt"])
    sys.exit(0 if mouse_ok and monitor_ok else 1)


if __name__ == "__main__":
    main()
