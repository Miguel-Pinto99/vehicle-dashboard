"""Rules that turn the vehicle state into warnings, free of ROS."""

from typing import Any, Dict


def evaluate_warnings(state: Any) -> Dict[str, bool]:
    """Return the fields of Warning_msg for a state with the fields of Can_msg."""
    moving_fast = state.velocidade >= 10
    return {
        "carregar": bool(
            state.carregador and (state.mudanca != "Park" or state.velocidade != 0)
        ),
        "porta": bool((state.porta_condutor or state.porta_outras) and moving_fast),
        "cinto": bool((state.alerta_cintop or state.alerta_cintoc) and moving_fast),
        "ac": state.autonomia_km <= 30 and state.intensidade_ac != 0,
        "reverse": state.mudanca == "Reverse",
        "autonomia": state.autonomia_perc <= 15,
        # No sensor provides these two yet.
        "limite_velocidade": False,
        "proximidade": False,
    }


def banner_text(carregar: bool, porta: bool, cinto: bool) -> str:
    """Text of the warnings module, by priority."""
    if carregar:
        return "Vehicle Charging"
    if porta:
        return "Close the door"
    if cinto:
        return "Seat belt"
    return ""
