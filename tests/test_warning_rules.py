from types import SimpleNamespace

import pytest

from vehicle_dashboard.can_frames import UNKNOWN
from vehicle_dashboard.warning_rules import banner_text, evaluate_warnings


def state(**changes):
    values = {
        "autonomia_perc": 80,
        "autonomia_km": 100,
        "velocidade": 0,
        "intensidade_ac": 0,
        "mudanca": "Park",
        "porta_condutor": False,
        "porta_outras": False,
        "alerta_cintop": False,
        "alerta_cintoc": False,
        "carregador": False,
    }
    values.update(changes)
    return SimpleNamespace(**values)


def test_nothing_to_warn():
    assert not any(evaluate_warnings(state()).values())


@pytest.mark.parametrize(
    "changes, warning",
    [
        ({"carregador": True, "mudanca": "Neutral"}, "carregar"),
        ({"porta_outras": True, "velocidade": 10}, "porta"),
        ({"alerta_cintoc": True, "velocidade": 10}, "cinto"),
        ({"autonomia_km": 30, "intensidade_ac": 1}, "ac"),
        ({"mudanca": "Reverse"}, "reverse"),
        ({"autonomia_perc": 15}, "autonomia"),
    ],
)
def test_each_warning(changes, warning):
    warnings = evaluate_warnings(state(**changes))
    assert [name for name, active in warnings.items() if active] == [warning]


def test_open_door_is_ignored_at_low_speed():
    assert not evaluate_warnings(state(porta_condutor=True, velocidade=9))["porta"]


def test_no_low_battery_warning_before_the_first_frame():
    unknown = state(autonomia_perc=UNKNOWN, autonomia_km=UNKNOWN, intensidade_ac=1)
    assert not any(evaluate_warnings(unknown).values())


def test_banner_priority():
    assert banner_text(True, True, True) == "Vehicle Charging"
    assert banner_text(False, True, True) == "Close the door"
    assert banner_text(False, False, True) == "Seat belt"
    assert banner_text(False, False, False) == ""
