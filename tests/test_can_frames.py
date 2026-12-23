import re
from pathlib import Path

import pytest

from vehicle_dashboard.can_frames import decode_frame


def frame(*values):
    return bytes(values).ljust(8, b"\0")


def test_body_flags():
    values = decode_frame(0x424, frame(0b10000000, 0b00000010, 0b00000001))
    assert values["alerta_cintop"] and not values["alerta_cintoc"]
    assert values["pisca_esq"] and not values["pisca_dir"]
    assert values["porta_outras"] and not values["porta_condutor"]


def test_air_conditioner():
    assert decode_frame(0x3A4, frame(0b10100111, 0x08)) == {
        "temperatura_ac": 7,
        "intensidade_ac": 8,
        "btn_tmax": True,
        "btn_imax": True,
    }


def test_speed_and_odometer_are_binary_numbers():
    values = decode_frame(0x412, frame(0, 50, 0x01, 0x02, 0x03))
    assert values == {"velocidade": 50, "contador_km": 66051}


@pytest.mark.parametrize(
    "code, gear",
    [(0x50, "Park"), (0x52, "Reverse"), (0x4E, "Neutral"), (0x44, "Foward")],
)
def test_gear(code, gear):
    assert decode_frame(0x418, frame(code)) == {"mudanca": gear}


def test_unknown_gear_keeps_the_previous_one():
    assert decode_frame(0x418, frame(0x99)) == {}


def test_range_battery_and_charger():
    assert decode_frame(0x346, frame(0, 0, 0, 0, 0, 0, 0, 80)) == {"autonomia_km": 80}
    assert decode_frame(0x374, frame(0, 210)) == {"autonomia_perc": 100}
    assert decode_frame(0x373, frame(0, 0, 0, 0)) == {"carregador": True}
    assert decode_frame(0x373, frame(0, 0, 128, 128)) == {"carregador": False}


def test_unknown_identifier():
    assert decode_frame(0x123, frame()) == {}


def test_short_frame():
    with pytest.raises(IndexError):
        decode_frame(0x346, b"\0\0")


def test_readme_example_matches_the_decoder():
    readme = (Path(__file__).parents[1] / "README.md").read_text(encoding="utf-8")
    frames = re.findall(r"^can0  (\w+)   \[8\]  ([\dA-F ]+)$", readme, re.MULTILINE)
    decoded = {}
    for identifier, data in frames:
        decoded.update(decode_frame(int(identifier, 16), bytes.fromhex(data)))

    message = re.search(r"```yaml\n(autonomia_perc.*?)```", readme, re.DOTALL)
    assert message
    shown = dict(line.split(": ") for line in message[1].splitlines())
    # No charger frame is in the example, so the field keeps its default.
    assert shown.pop("carregador") == "False"
    assert {name: value.strip('"') for name, value in shown.items()} == {
        name: str(int(value) if isinstance(value, float) else value)
        for name, value in decoded.items()
    }
