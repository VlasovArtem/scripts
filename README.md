# scripts

## mac-switch

Switches one monitor, a Logitech MX Master 3 and a Wobkey Rainy 75 between two
Macs with one key press on the keyboard.

Press **Fn+F1** for Mac 1 or **Fn+F2** for Mac 2. The Mac you leave notices the
keyboard disconnecting and sends the mouse and monitor after it. The Mac you
arrive at also asks the monitor to show its input.

| File | Purpose |
|---|---|
| `fn-switch.py` | Watches the keyboard and triggers the switch |
| `switch-mac.py` | Sends the mouse and monitor to the other Mac |
| `config.py` | Reads the settings from `.env` |
| `.env.example` | Settings template |

### Requirements

- Two Apple Silicon Macs, each on its own monitor input
- A monitor with DDC/CI turned on
- Mouse and keyboard paired with both Macs over Bluetooth:
  Mac 1 on channel 1, Mac 2 on channel 2
- `brew install m1ddc hidapi`

### Setup (on both Macs)

```sh
git clone https://github.com/VlasovArtem/scripts ~/git/scripts
cd ~/git/scripts/mac-switch
cp .env.example .env
open -e .env
```

Use the same values on both Macs, except `THIS_MAC`, which is `1` on Mac 1 and
`2` on Mac 2. To find a Mac's input number, run `m1ddc get input` on it while it
is showing on the monitor. `.env` is not committed.

Allow your terminal app in System Settings > Privacy & Security >
**Input Monitoring**, then quit and reopen it.

### Usage

```sh
/usr/bin/python3 switch-mac.py --check   # find the mouse, switch nothing
/usr/bin/python3 switch-mac.py --mouse   # send only the mouse
/usr/bin/python3 switch-mac.py           # send mouse and monitor
/usr/bin/python3 fn-switch.py --watch    # report keyboard changes only
/usr/bin/python3 fn-switch.py            # normal use, on both Macs
```

### Good to know

- If no key was pressed for `TYPED_WITHIN` seconds, a disconnect is treated as
  the keyboard going to sleep. Tap a key before switching.
- Turning the keyboard off right after typing also triggers a switch.
- The mouse can only be sent away by the Mac it is connected to. If it gets
  stuck, use the button underneath it.
- Logitech USB receivers are not supported, only Bluetooth.
