"""Saatva adjustable-base Bluetooth frames.

The current Saatva app writes five-byte commands to the bed receiver:

    6E 01 <side> <code> <checksum>

The checksum is the low eight bits of the sum of the first four bytes.
Side 00 is the normal bed. A split base uses one receiver per side, and each
receiver still takes side 00.
"""

SERVICE_UUID = "0000fee9-0000-1000-8000-00805f9b34fb"
WRITE_UUID = "d44bc439-abfd-45a2-b575-925416129600"
NOTIFY_UUID = "d44bc439-abfd-45a2-b575-925416129601"

REFRESH_SECONDS = 0.1

# Movement repeats while the button is held. Letting go stops the repeats.
# The Saatva app does not send a separate stop packet.
HOLD_CODES = {
    "head_up": 0x24,
    "head_down": 0x25,
    "feet_up": 0x26,
    "feet_down": 0x27,
}

TAP_CODES = {
    "flat": 0x31,
    "zero_g": 0x45,
    "anti_snore": 0x46,
    "memory_1": 0x2E,
    "memory_2": 0x2F,
    "save_memory_1": 0x2B,
    "save_memory_2": 0x2C,
    "tv": 0x58,
    "light": 0x3C,
    "massage": 0x5D,
    "massage_mode": 0x48,
    "head_massage_up": 0x4C,
    "head_massage_down": 0x4D,
    "foot_massage_up": 0x4E,
    "foot_massage_down": 0x4F,
    "massage_timer_10": 0x5F,
    "massage_timer_20": 0x63,
}


def frame(code: int, side: int = 0) -> bytes:
    body = bytes((0x6E, 0x01, side & 0xFF, code & 0xFF))
    return body + bytes((sum(body) & 0xFF,))


def command_frame(name: str, side: int = 0) -> bytes:
    if name in HOLD_CODES:
        return frame(HOLD_CODES[name], side)
    if name in TAP_CODES:
        return frame(TAP_CODES[name], side)
    raise KeyError(name)
