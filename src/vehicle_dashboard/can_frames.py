"""Decoding of the ATLASCAR2 CAN frames, free of ROS so it can be tested alone.

The returned keys are the field names of msg/Can_msg.msg.
"""

from typing import Dict, Union

Value = Union[int, float, bool, str]

# Battery and range values until their first frame arrives. Below anything a
# frame can decode to.
UNKNOWN = -1000

GEARS = {0x50: "Park", 0x52: "Reverse", 0x4E: "Neutral", 0x44: "Foward"}


def _bit(byte: int, position: int) -> bool:
    """Return one bit of a byte, position 0 being the most significant one."""
    return bool(byte >> (7 - position) & 1)


def _decode_body(data: bytes) -> Dict[str, Value]:
    return {
        "alerta_cintoc": _bit(data[0], 1),
        "alerta_cintop": _bit(data[0], 0),
        "porta_condutor": _bit(data[2], 6),
        "porta_outras": _bit(data[2], 7),
        "parabrisas_frente": _bit(data[1], 4),
        "parabrisas_atras": _bit(data[1], 3),
        "pisca_esq": _bit(data[1], 6),
        "pisca_dir": _bit(data[1], 7),
        "medios": _bit(data[1], 1),
        "maximos": _bit(data[1], 2),
    }


def _decode_air_conditioner(data: bytes) -> Dict[str, Value]:
    return {
        "temperatura_ac": data[0] & 0x0F,
        "intensidade_ac": data[1] & 0x0F,
        "btn_tmax": _bit(data[0], 2),
        "btn_imax": _bit(data[0], 0),
    }


def _decode_speed(data: bytes) -> Dict[str, Value]:
    return {
        "velocidade": data[1],
        "contador_km": data[2] * 65536 + data[3] * 256 + data[4],
    }


def _decode_gear(data: bytes) -> Dict[str, Value]:
    # Unknown codes are ignored so the last valid gear stays on screen.
    return {"mudanca": GEARS[data[0]]} if data[0] in GEARS else {}


def _decode_range(data: bytes) -> Dict[str, Value]:
    return {"autonomia_km": data[7]}


def _decode_battery(data: bytes) -> Dict[str, Value]:
    return {"autonomia_perc": (data[1] - 10) / 2}


def _decode_charger(data: bytes) -> Dict[str, Value]:
    battery_flow = (data[2] * 256 + (data[3] - 128) * 128) / 100
    return {"carregador": battery_flow < 0}


DECODERS = {
    0x424: _decode_body,
    0x3A4: _decode_air_conditioner,
    0x412: _decode_speed,
    0x418: _decode_gear,
    0x346: _decode_range,
    0x374: _decode_battery,
    0x373: _decode_charger,
}


def decode_frame(arbitration_id: int, data: bytes) -> Dict[str, Value]:
    """Decode one frame; unknown identifiers give an empty dict.

    Raises IndexError if the frame is shorter than its decoder needs.
    """
    decoder = DECODERS.get(arbitration_id)
    return decoder(data) if decoder else {}
