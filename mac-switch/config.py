"""Reads the .env file next to the scripts."""
import os
import sys

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def read_env(path=ENV_FILE):
    if not os.path.exists(path):
        sys.exit(f"Missing {path}\nCreate it with: cp .env.example .env")
    values = {}
    with open(path, encoding="utf-8") as file:
        for line in file:
            line = line.split("#", 1)[0].strip()
            if "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip("\"'")
    return values


def number(env, key, allowed=None, default=None):
    text = env.get(key) or default
    try:
        value = int(text)
    except (TypeError, ValueError):
        sys.exit(f"{key} in .env must be a number.")
    if allowed and value not in allowed:
        sys.exit(f"{key} in .env must be one of {', '.join(map(str, allowed))}.")
    return value


def load():
    env = read_env()
    this = number(env, "THIS_MAC", (1, 2))
    other = 3 - this
    try:
        vendor, product = env.get("KEYBOARD_ID", "245a:8276").split(":")
        keyboard = (int(vendor, 16), int(product, 16))
    except ValueError:
        sys.exit("KEYBOARD_ID in .env must look like 245a:8276.")
    return {
        "my_input": number(env, f"MAC{this}_INPUT"),
        "other_input": number(env, f"MAC{other}_INPUT"),
        "other_mouse_channel": number(env, f"MAC{other}_MOUSE_CHANNEL", (1, 2, 3)),
        "lg_alt": env.get("LG_ALT", "false").lower() in ("1", "true", "yes"),
        "typed_within": number(env, "TYPED_WITHIN", default="60"),
        "keyboard": keyboard,
    }
