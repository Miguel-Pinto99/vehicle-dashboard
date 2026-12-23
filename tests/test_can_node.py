"""CAN node without ROS: rospy and the generated messages are stubbed."""

import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock

import can
import pytest


@pytest.fixture
def node(monkeypatch):
    rospy = MagicMock()
    messages = ModuleType("vehicle_dashboard.msg")
    messages.Can_msg = SimpleNamespace
    monkeypatch.setitem(sys.modules, "rospy", rospy)
    monkeypatch.setitem(sys.modules, "vehicle_dashboard.msg", messages)
    monkeypatch.delitem(sys.modules, "can_node", raising=False)
    import can_node

    return can_node


@pytest.mark.parametrize(
    "error", [OSError("No such device"), can.CanError("interface down")]
)
def test_missing_can_interface_is_logged_and_not_fatal(node, monkeypatch, error):
    monkeypatch.setattr(can.interface, "Bus", MagicMock(side_effect=error))

    assert node.open_bus() is None
    message = node.rospy.logwarn_throttle.call_args[0][1]
    assert "unavailable" in message and "no CAN data is published" in message


def test_state_accumulates_across_frames(node):
    def frame(identifier, *values):
        return SimpleNamespace(
            arbitration_id=identifier, data=bytes(values).ljust(8, b"\0")
        )

    bus = MagicMock()
    bus.recv.side_effect = [
        frame(0x374, 0, 211),
        None,
        SimpleNamespace(arbitration_id=0x346, data=b""),
        frame(0x123),
        frame(0x412, 0, 30),
    ]
    node.rospy.is_shutdown.side_effect = [False] * 5 + [True]
    pub = MagicMock()
    msg = SimpleNamespace()

    node.publish_frames(bus, pub, msg)

    assert pub.publish.call_count == 2
    assert msg.autonomia_perc == 100 and isinstance(msg.autonomia_perc, int)
    assert msg.velocidade == 30
    node.rospy.logwarn_throttle.assert_called_once()


def test_node_waits_for_the_interface_and_reconnects_after_a_failure(node, monkeypatch):
    bus = MagicMock()
    bus.recv.side_effect = OSError("Network is down")
    monkeypatch.setattr(node, "open_bus", MagicMock(side_effect=[None, bus]))
    node.rospy.is_shutdown.side_effect = [False, False, False, False, True, True]

    node.main()

    assert node.open_bus.call_count == 2
    bus.shutdown.assert_called_once()
    node.rospy.logerr.assert_called_once()


def test_battery_and_range_are_unknown_until_their_frames_arrive(node, monkeypatch):
    bus = MagicMock()
    bus.recv.side_effect = OSError("Network is down")
    monkeypatch.setattr(node, "open_bus", MagicMock(return_value=bus))
    publish = MagicMock()
    monkeypatch.setattr(node, "publish_frames", publish)
    node.rospy.is_shutdown.side_effect = [False, True, True]

    node.main()

    msg = publish.call_args[0][2]
    assert (msg.autonomia_perc, msg.autonomia_km) == (-1000, -1000)
