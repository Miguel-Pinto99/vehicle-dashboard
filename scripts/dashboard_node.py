#!/usr/bin/env python3
"""Kivy dashboard fed by the can_messages and warning_messages topics."""

import os
import socket
import sys
import threading

import rosgraph
import rospy
from kivy.clock import Clock
from kivy.logger import Logger
from kivy.resources import resource_add_path

from vehicle_dashboard import ui
from vehicle_dashboard.ui import RESOURCES_DIR

TILE_HOST = "tile.openstreetmap.org"


def check_map_server():
    try:
        socket.create_connection((TILE_HOST, 443), timeout=3).close()
    except OSError as error:
        rospy.logwarn(
            f"Map server unreachable ({error}): only cached tiles will be shown"
        )


def main() -> int:
    ros_online = rosgraph.is_master_online()
    if ros_online:
        # Kivy sends stderr to its own logger, which rospy's logging setup mutes.
        # Restore it first: rospy keeps the stream it finds when the node starts.
        sys.stderr = sys.__stderr__
        rospy.init_node("dashboard_node", anonymous=True)
        Logger.disabled = False
    else:
        # rospy logging needs a node, so plain stderr is used here.
        print("ROS master not found: no live data", file=sys.stderr)

    if sys.platform.startswith("linux") and not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    ):
        message = "No display found: set DISPLAY (and allow X11 access) or use xvfb-run"
        rospy.logfatal(message)
        print(message, file=sys.stderr)
        return 1

    resource_add_path(str(RESOURCES_DIR))
    resource_add_path(str(RESOURCES_DIR / "kv"))
    if not ui.VideoProvider:
        rospy.logwarn("No video provider: rear and side views stay empty")
    rospy.logwarn("No camera is read: rear and side views are recorded videos")
    rospy.logwarn("No GPS receiver is read: the map shows a fixed position")
    threading.Thread(target=check_map_server, daemon=True).start()

    app = ui.DashboardApp(ros_online)
    if ros_online:
        # Kivy does not stop by itself when roslaunch asks the node to quit.
        rospy.on_shutdown(lambda: Clock.schedule_once(lambda dt: app.stop()))
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
