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
| `install.sh` | Runs `fn-switch.py` in the background at every login |
| `launcher.c` | Small app that holds the permission for `install.sh` |
| `list-devices.py` | Shows keyboard and mouse IDs |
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
`2` on Mac 2. `.env` is not committed. The next two sections show how to find the
numbers.

#### Monitor input number (`MAC1_INPUT`, `MAC2_INPUT`)

Run this on each Mac while that Mac is showing on the monitor:

```sh
m1ddc get input
```

The number from Mac 1 is `MAC1_INPUT`, the number from Mac 2 is `MAC2_INPUT`.

| Number | Usual input |
|---|---|
| 15, 16 | DisplayPort 1, 2 |
| 17, 18, 19 | HDMI 1, 2, 3 |
| 25, 26, 27 | USB-C 1, 2, 3 |

Some monitors report 0 or the wrong number. Then try the likely ones, for example
`m1ddc set input 25`. The right one makes the monitor show the other Mac. Use the
monitor's input button to come back.

Check that the Mac sees the monitor with `m1ddc display list`.

#### Keyboard ID (`KEYBOARD_ID`)

Connect the keyboard over **Bluetooth** and run this on each Mac:

```sh
/usr/bin/python3 list-devices.py
```

```text
046d:b023  MX Master 3 Mac  (keyboard, mouse)
245a:8276  Rainy 75-1  (keyboard, mouse)
```

Copy the ID in front of the keyboard's name. Run it on both Macs, because the ID
could differ between Bluetooth channels. It is different over USB cable.

#### Permission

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

### Run in the background

Once `fn-switch.py` works in the terminal, stop it with Ctrl+C and run this on
both Macs:

```sh
./install.sh
```

It starts now and at every login, and restarts if it crashes. The script builds
a small app, `~/Applications/Mac Switch.app`, which needs its **own** Input
Monitoring permission, separate from the terminal's. macOS should ask for it. If
it does not, add the app in System Settings > Privacy & Security > Input
Monitoring. Run `./install.sh` again after allowing it.

```sh
tail -f ~/Library/Logs/mac-switch.log   # see what it does
./install.sh                            # restart after changing .env
./install.sh uninstall                  # stop and remove
```

If you move the folder, run `./install.sh` again.

### Good to know

- If no key was pressed for `TYPED_WITHIN` seconds, a disconnect is treated as
  the keyboard going to sleep. Tap a key before switching.
- Turning the keyboard off right after typing also triggers a switch.
- The mouse can only be sent away by the Mac it is connected to. If it gets
  stuck, use the button underneath it.
- Logitech USB receivers are not supported, only Bluetooth.
