#!/usr/bin/env python3
"""ROS node that reads the vehicle CAN bus and publishes it on can_messages."""

import can
import rospy

from vehicle_dashboard.can_frames import UNKNOWN, decode_frame
from vehicle_dashboard.msg import Can_msg

CHANNEL = "can0"
RETRY_SECONDS = 5


def open_bus():
    """Return the CAN bus, or None when there is no usable interface."""
    try:
        return can.interface.Bus(channel=CHANNEL, interface="socketcan")
    except (OSError, can.CanError) as error:
        rospy.logwarn_throttle(
            60,
            f"CAN interface '{CHANNEL}' unavailable ({error}). Idle: no CAN data is "
            f"published, retrying every {RETRY_SECONDS} s. To simulate values, use "
            "the rqt publisher on /can_messages.",
        )
        return None


def publish_frames(bus, pub, msg) -> None:
    """Publish the accumulated vehicle state after each known frame."""
    while not rospy.is_shutdown():
        frame = bus.recv(timeout=1.0)
        if frame is None:
            continue
        try:
            values = decode_frame(frame.arbitration_id, frame.data)
        except IndexError:
            rospy.logwarn_throttle(
                10, f"Short CAN frame ignored: id {frame.arbitration_id:#x}"
            )
            continue
        if not values:
            continue
        # Each frame carries only part of the state, so the rest must persist.
        for field, value in values.items():
            setattr(msg, field, int(value) if isinstance(value, float) else value)
        pub.publish(msg)


def main() -> None:
    rospy.init_node("can_node", anonymous=True)
    pub = rospy.Publisher("can_messages", Can_msg, queue_size=10)
    msg = Can_msg(mudanca="Nada", autonomia_perc=UNKNOWN, autonomia_km=UNKNOWN)

    while not rospy.is_shutdown():
        bus = open_bus()
        if bus is not None:
            rospy.loginfo(f"Reading CAN interface '{CHANNEL}'")
            try:
                publish_frames(bus, pub, msg)
            except (OSError, can.CanError) as error:
                rospy.logerr(f"CAN interface '{CHANNEL}' failed: {error}")
            finally:
                bus.shutdown()
        if not rospy.is_shutdown():
            rospy.sleep(RETRY_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
