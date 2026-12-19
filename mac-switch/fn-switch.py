#!/usr/bin/python3
"""Press Fn+F1/F2 on the Rainy 75: mouse and monitor follow the keyboard.

Keyboard leaves this Mac:  runs switch-mac.py (mouse and monitor go).
Keyboard comes back:       brings the monitor back to this Mac.
The mouse can only be sent away by the Mac it is connected to, so it has
to be sent back by the other Mac or with the button underneath it.
Settings come from .env (see .env.example). Sends nothing to the keyboard.

  python3 fn-switch.py --watch   only report what it sees, switch nothing
  python3 fn-switch.py           switch for real (Ctrl+C stops it)
"""
import ctypes as C
import os
import subprocess
import sys
import time

import config

POLL = 0.3                    # seconds between checks
GONE_CHECKS = 2               # missing this often in a row = really gone
MAC_SLEPT = 5                 # a longer gap between checks = Mac was asleep

HERE = os.path.dirname(os.path.abspath(__file__))
SWITCH = os.path.join(HERE, "switch-mac.py")


def keyboard_present(lib, keyboard):
    devices = lib.hid_enumerate(*keyboard)
    present = bool(devices)
    lib.hid_free_enumeration(devices)
    return present


def make_idle_timer():
    """Return a function giving the seconds since the last key press."""
    graphics = C.CDLL("/System/Library/Frameworks/ApplicationServices.framework"
                      "/ApplicationServices")
    since = graphics.CGEventSourceSecondsSinceLastEventType
    since.restype = C.c_double
    since.argtypes = [C.c_int32, C.c_uint32]
    hardware, key_down, modifier = 1, 10, 12
    return lambda: min(since(hardware, key_down), since(hardware, modifier))


def log(text):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), text, flush=True)


def check_permission():
    """Moving the mouse needs Input Monitoring. Ask for it if missing."""
    iokit = C.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
    iokit.IOHIDCheckAccess.restype = C.c_uint32
    iokit.IOHIDCheckAccess.argtypes = [C.c_uint32]
    iokit.IOHIDRequestAccess.restype = C.c_bool
    iokit.IOHIDRequestAccess.argtypes = [C.c_uint32]
    listen, granted = 1, 0
    if iokit.IOHIDCheckAccess(listen) == granted:
        return
    program = os.environ.get("MAC_SWITCH_APP", "your terminal app")
    log("Input Monitoring is not allowed yet, so the mouse will not switch.")
    log(f"Allow this program, then restart: {program}")
    iokit.IOHIDRequestAccess(listen)


def watch(lib, keyboard, typed_within, idle, on_leave, on_return,
          sleep=time.sleep, clock=time.time):
    connected = keyboard_present(lib, keyboard)
    log("Keyboard connected." if connected else "Waiting for the keyboard.")
    missing, last = 0, clock()
    while True:
        sleep(POLL)
        now, gap = clock(), clock() - last
        last = now
        present = keyboard_present(lib, keyboard)
        if gap > MAC_SLEPT:
            missing = 0
            if not present:
                connected = False
        if present:
            returned = not connected
            connected, missing = True, 0
            if returned:
                log("Keyboard connected.")
                on_return()
        elif connected:
            missing += 1
            if missing >= GONE_CHECKS:
                connected, missing = False, 0
                seconds = idle()
                if seconds <= typed_within:
                    log(f"Keyboard left, last key {seconds:.0f}s ago: switching.")
                    on_leave()
                else:
                    log(f"Keyboard left, last key {seconds:.0f}s ago: ignored.")


def main():
    import runpy
    settings = config.load()
    tools = runpy.run_path(SWITCH)
    lib = tools["load_hidapi"]()
    if "--watch" in sys.argv[1:]:
        def action():
            log("(watch only, nothing switched)")
        come_back = action
    else:
        def action():
            subprocess.run([sys.executable, SWITCH])

        def come_back():
            value = settings["my_input"]
            log(f"Bringing the monitor back to input {value}.")
            # The Mac may need a moment to see the monitor again.
            for _ in range(5):
                if tools["switch_monitor"](value, settings["lg_alt"]):
                    break
                time.sleep(1)
    check_permission()
    try:
        watch(lib, settings["keyboard"], settings["typed_within"],
              make_idle_timer(), action, come_back)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
