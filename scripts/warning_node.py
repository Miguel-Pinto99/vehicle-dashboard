#!/usr/bin/env python3
"""ROS node that derives warnings from can_messages."""

import rospy

from vehicle_dashboard.msg import Can_msg, Warning_msg
from vehicle_dashboard.warning_rules import evaluate_warnings


def main() -> None:
    rospy.init_node("warning_node", anonymous=True)
    # One publisher for the whole node: a new one per message loses messages.
    pub = rospy.Publisher("warning_messages", Warning_msg, queue_size=10)
    rospy.Subscriber(
        "can_messages",
        Can_msg,
        lambda msg: pub.publish(Warning_msg(**evaluate_warnings(msg))),
    )
    rospy.spin()


if __name__ == "__main__":
    main()
