#!/bin/bash
# Run fn-switch.py in the background, now and at every login.
#   ./install.sh             install, or restart after changing .env
#   ./install.sh uninstall   stop and remove
set -euo pipefail

LABEL="com.vlasovartem.mac-switch"
PYTHON="/usr/bin/python3"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$HOME/Library/Logs/mac-switch.log"
DOMAIN="gui/$(id -u)"

launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true

if [ "${1:-}" = "uninstall" ]; then
    rm -f "$PLIST"
    echo "Removed. Log kept at $LOG"
    exit 0
elif [ -n "${1:-}" ]; then
    echo "Usage: ./install.sh [uninstall]" >&2
    exit 2
fi

for file in /opt/homebrew/bin/m1ddc /opt/homebrew/lib/libhidapi.dylib; do
    if [ ! -e "$file" ]; then
        echo "Missing $file. Run: brew install m1ddc hidapi" >&2
        exit 1
    fi
done

# Stops here with a clear message if .env is missing or wrong.
(cd "$HERE" && "$PYTHON" -c "import config; config.load()")

sleep 1
if pgrep -f "fn-switch.py" >/dev/null; then
    echo "fn-switch.py is still running in a terminal. Stop it with Ctrl+C first." >&2
    exit 1
fi

mkdir -p "$(dirname "$PLIST")" "$(dirname "$LOG")"
"$PYTHON" - "$PLIST" "$LABEL" "$PYTHON" "$HERE/fn-switch.py" "$LOG" <<'PY'
import plistlib
import sys

path, label, python, script, log = sys.argv[1:]
with open(path, "wb") as file:
    plistlib.dump({
        "Label": label,
        "ProgramArguments": [python, script],
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 30,
        "ProcessType": "Interactive",
        "StandardOutPath": log,
        "StandardErrorPath": log,
    }, file)
PY

launchctl bootstrap "$DOMAIN" "$PLIST"
echo "Running in the background, now and at every login."
echo
sleep 3
tail -n 5 "$LOG" 2>/dev/null || true
