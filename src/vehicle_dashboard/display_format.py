"""Icon names and labels shown by the dashboard, free of Kivy."""

from typing import Optional

from vehicle_dashboard.can_frames import UNKNOWN

GEAR_ICONS = {
    "Park": "alpha-p-box-outline",
    "Reverse": "alpha-r-box-outline",
    "Neutral": "alpha-n-box-outline",
    "Foward": "alpha-d-box-outline",
}


def shown(value: int) -> str:
    """Text of a value that may not have been received yet."""
    return "--" if value == UNKNOWN else str(value)


def battery_icon(percent: int, charging: bool) -> Optional[str]:
    """Material icon for the battery level, or None outside 0-100."""
    if not 0 <= percent <= 100:
        return None
    level = max(10, (percent + 9) // 10 * 10)
    if charging:
        return f"battery-charging-{level}"
    return "battery" if level == 100 else f"battery-{level}"


def ac_temperature_label(position: int) -> Optional[str]:
    """Label of the temperature knob (0 off, 7 neutral), or None if unknown."""
    if position == 0:
        return "Off"
    if 1 <= position <= 6:
        return f"Cold-{7 - position}"
    if position == 7:
        return "Neutral"
    if 8 <= position <= 13:
        return f"Hot-{position - 7}"
    return None


def ac_fan_label(level: int) -> Optional[str]:
    """Label of the fan level, or None if unknown."""
    if level == 0:
        return "Off"
    return f"Level {level}" if 1 <= level <= 8 else None
