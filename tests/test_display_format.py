import pytest

from vehicle_dashboard.can_frames import UNKNOWN
from vehicle_dashboard.display_format import (
    ac_fan_label,
    ac_temperature_label,
    battery_icon,
    shown,
)


@pytest.mark.parametrize(
    "percent, charging, icon",
    [
        (100, False, "battery"),
        (91, False, "battery"),
        (90, False, "battery-90"),
        (11, False, "battery-20"),
        (0, False, "battery-10"),
        (95, True, "battery-charging-100"),
        (10, True, "battery-charging-10"),
        (-5, False, None),
        (101, False, None),
    ],
)
def test_battery_icon(percent, charging, icon):
    assert battery_icon(percent, charging) == icon


def test_ac_labels():
    assert [ac_temperature_label(i) for i in (0, 1, 6, 7, 8, 13, 14)] == [
        "Off",
        "Cold-6",
        "Cold-1",
        "Neutral",
        "Hot-1",
        "Hot-6",
        None,
    ]
    assert [ac_fan_label(i) for i in (0, 8, 9)] == ["Off", "Level 8", None]


def test_values_not_received_yet_show_as_dashes():
    assert shown(UNKNOWN) == "--"
    assert shown(0) == "0"
    assert battery_icon(UNKNOWN, False) is None
