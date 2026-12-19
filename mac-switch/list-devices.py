#!/usr/bin/python3
"""List keyboards and mice with the IDs used in .env. Changes nothing."""
import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = {(1, 6): "keyboard", (1, 2): "mouse"}


def main():
    lib = runpy.run_path(os.path.join(HERE, "switch-mac.py"))["load_hidapi"]()
    devices = item = lib.hid_enumerate(0, 0)
    found = {}
    while item:
        info = item.contents
        kind = KINDS.get((info.usage_page, info.usage))
        if kind and info.vendor:
            key = (f"{info.vendor:04x}:{info.product:04x}", info.name or "?")
            found.setdefault(key, set()).add(kind)
        item = info.next
    lib.hid_free_enumeration(devices)
    for (device_id, name), kinds in sorted(found.items()):
        print(f"{device_id}  {name}  ({', '.join(sorted(kinds))})")
    if not found:
        print("No external keyboard or mouse found.")


if __name__ == "__main__":
    main()
