#!/usr/bin/env python3
"""Kivy dashboard fed by the can_messages and warning_messages topics."""

import os
import socket
import sys
import threading
import time
from pathlib import Path

import rosgraph
import rospy
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.video import Video as VideoProvider
from kivy.lang import Builder
from kivy.logger import Logger
from kivy.properties import BooleanProperty, ObjectProperty, StringProperty
from kivy.resources import resource_add_path
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy_garden.mapview import MapView
from kivymd.app import MDApp
from kivymd.uix.button import MDRectangleFlatButton
from kivymd.uix.dialog import MDDialog
from vehicle_dashboard.msg import Can_msg, Warning_msg

from display_format import GEAR_ICONS, ac_fan_label, ac_temperature_label, battery_icon
from warning_rules import banner_text

# Assets are next to this file, but roslaunch starts nodes from another folder.
SRC_DIR = Path(__file__).resolve().parent

RED = [1.0, 0.0, 0.0, 0.6]
TILE_HOST = "tile.openstreetmap.org"


class MainLayout(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.autonomia_perc = 0
        self.contador_km = None
        self.trip_start_km = None
        self.banner_busy = False
        self.speed_flash_busy = False
        self.low_battery_shown = False
        self.dialogs = {}
        self.sounds = {}
        Clock.schedule_once(self.start)

    def start(self, dt):
        self.app = MDApp.get_running_app()
        for name in ("audio1.mp3", "audio2.mp3"):
            self.sounds[name] = SoundLoader.load(str(SRC_DIR / "audio" / name))
            if self.sounds[name] is None:
                rospy.logwarn(f"Cannot play {name}: warnings are shown on screen only")
        if self.app.ros_online:
            # ROS callbacks run in other threads; widgets may only change in Kivy's.
            rospy.Subscriber("warning_messages", Warning_msg, self.on_warning_message)
            rospy.Subscriber("can_messages", Can_msg, self.on_can_message)

    def on_warning_message(self, msg):
        Clock.schedule_once(lambda dt: self.show_warnings(msg))

    def on_can_message(self, msg):
        Clock.schedule_once(lambda dt: self.show_vehicle_state(msg))

    def show_warnings(self, warn):
        self.switch_screen(warn.reverse, "reverse_screen", "right", "left")
        self.switch_screen(warn.proximidade, "close_screen", "left", "right")

        if self.app.warnings_enabled:
            text = banner_text(warn.carregar, warn.porta, warn.cinto)
            if text and not self.banner_busy:
                self.banner_busy = True
                self.ids.warnings.text = text
                Clock.schedule_once(self.flash_banner, 0.85)
                Clock.schedule_once(lambda dt: self.play("audio1.mp3"), 0.85)

            if warn.ac and not self.banner_busy:
                self.banner_busy = True
                self.open_dialog(
                    "ac",
                    "Low autonomy. Turn off the air conditioner!",
                    lambda: Clock.schedule_once(self.release_banner, 5),
                )

            if warn.autonomia and not self.low_battery_shown:
                self.low_battery_shown = True
                self.open_dialog(
                    "battery",
                    "Low autonomy! 15%",
                    lambda: Clock.schedule_once(self.rearm_low_battery, 1),
                )
            if self.autonomia_perc > 11:
                self.low_battery_shown = False

            if warn.limite_velocidade and not self.speed_flash_busy:
                self.speed_flash_busy = True
                Clock.schedule_once(self.flash_speed, 0.85)
                Clock.schedule_once(lambda dt: self.play("audio1.mp3"), 0.85)
            elif not warn.limite_velocidade:
                self.ids.mdcard_velocidade.md_bg_color = (
                    self.app.theme_cls.divider_color
                )

        if not (warn.carregar or warn.porta or warn.cinto):
            self.ids.mdcard_warns.md_bg_color = self.app.theme_cls.divider_color
            self.ids.warnings.text = ""

    def show_vehicle_state(self, msg):
        self.autonomia_perc = msg.autonomia_perc
        self.contador_km = msg.contador_km

        ids = self.ids
        reverse = self.manager.get_screen("reverse_screen").ids
        close = self.manager.get_screen("close_screen").ids

        ids.autonomia_km_label.text = str(msg.autonomia_km)
        ids.autonomia_perc_label.text = str(msg.autonomia_perc)
        ids.contador_km_label.text = str(msg.contador_km)
        ids.velocidade_label.text = str(msg.velocidade)
        reverse.velocidade_label2.text = str(msg.velocidade)
        reverse.battery_value.text = str(msg.autonomia_perc)
        close.velocidade_label3.text = str(msg.velocidade)
        close.battery_value.text = str(msg.autonomia_perc)
        self.show_trip_distance()

        if msg.mudanca in GEAR_ICONS:
            ids.icon_mudancas.icon = GEAR_ICONS[msg.mudanca]
        close.icon_mudancas1.icon = ids.icon_mudancas.icon

        icon = battery_icon(msg.autonomia_perc, msg.carregador)
        if icon:
            ids.icon_bateria.icon = icon

        door_open = msg.porta_condutor or msg.porta_outras
        ids.icon_portas.icon = "car-door" if door_open else ""
        lights_on = msg.medios or msg.maximos
        ids.lights_icon.icon = "car-parking-lights" if lights_on else ""
        ids.pisca_esq_icon.icon = "arrow-left-bold-outline" if msg.pisca_esq else ""
        ids.pisca_dir_icon.icon = "arrow-right-bold-outline" if msg.pisca_dir else ""
        wipers_on = msg.parabrisas_frente or msg.parabrisas_atras
        ids.parabrisas_icon.icon = "car-windshield-outline" if wipers_on else ""

        ids.ac_temp_label.text = (
            ac_temperature_label(msg.temperatura_ac) or ids.ac_temp_label.text
        )
        ids.ac_int_label.text = (
            ac_fan_label(msg.intensidade_ac) or ids.ac_int_label.text
        )
        ids.icon_ac_imax.icon = "alpha-m-circle" if msg.btn_imax else ""
        ids.icon_solf.icon = "air-filter" if msg.btn_tmax else ""

    def switch_screen(self, active, screen, enter_direction, leave_direction):
        if active and self.manager.current == "main_screen":
            self.manager.current = screen
            self.manager.transition.direction = enter_direction
        elif not active and self.manager.current == screen:
            self.manager.current = "main_screen"
            self.manager.transition.direction = leave_direction

    def open_dialog(self, key, text, on_close):
        if key not in self.dialogs:

            def close(button):
                on_close()
                self.dialogs[key].dismiss()

            self.dialogs[key] = MDDialog(
                auto_dismiss=False,
                title="Warning",
                text=text,
                buttons=[MDRectangleFlatButton(text="Close", on_release=close)],
            )
        self.play("audio2.mp3")
        self.dialogs[key].open()

    def release_banner(self, dt):
        self.banner_busy = False

    def rearm_low_battery(self, dt):
        if self.autonomia_perc > 10:
            self.low_battery_shown = False

    def toggle_red(self, card):
        base = self.app.theme_cls.divider_color
        card.md_bg_color = RED if card.md_bg_color == base else base

    def flash_banner(self, dt):
        self.toggle_red(self.ids.mdcard_warns)
        self.banner_busy = False

    def flash_speed(self, dt):
        self.toggle_red(self.ids.mdcard_velocidade)
        self.speed_flash_busy = False

    def play(self, name):
        sound = self.sounds.get(name)
        if sound:
            sound.volume = 1
            sound.play()

    def restart_trip(self):
        """Reset the relative odometer."""
        if self.contador_km is None:
            rospy.logwarn("No odometer value received yet: trip not reset")
            return
        self.trip_start_km = self.contador_km
        self.show_trip_distance()

    def show_trip_distance(self):
        if self.trip_start_km is not None:
            self.ids.contador_parcial.text = str(self.contador_km - self.trip_start_km)


class ContentNavigationDrawer(BoxLayout):
    screen_manager = ObjectProperty()
    nav_drawer = ObjectProperty()


class ReverseLayout(Screen):
    pass


class CloseLayout(Screen):
    pass


class WindowManager(ScreenManager):
    reverse_screen = ObjectProperty()
    main_screen = ObjectProperty()


class RootScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Clock.schedule_interval(self.update_clock, 0.5)

    def update_clock(self, dt):
        self.ids.time.title = time.asctime()


class Gps(MapView):
    pass


class DisplayApp(MDApp):
    hours = time.asctime()
    warnings_enabled = BooleanProperty(True)
    tile_cache_dir = StringProperty(str(SRC_DIR / "cache"))

    def __init__(self, ros_online, **kwargs):
        super().__init__(**kwargs)
        self.ros_online = ros_online

    def video_source(self, name):
        """Path of a recorded clip, empty when Kivy cannot play video."""
        return str(SRC_DIR / "video" / name) if VideoProvider else ""

    def build(self):
        self.font1 = "fonts/digital-dream/digital-7.ttf"
        self.font2 = "fonts/rubik/rubik-light.ttf"
        self.font3 = "fonts/bebas/bebas-regular.ttf"

        Builder.load_file(str(SRC_DIR / "build.kv"))

        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "BlueGray"

        return RootScreen()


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

    resource_add_path(str(SRC_DIR))
    if not VideoProvider:
        rospy.logwarn("No video provider: rear and side views stay empty")
    rospy.logwarn("No camera is read: rear and side views are recorded videos")
    rospy.logwarn("No GPS receiver is read: the map shows a fixed position")
    threading.Thread(target=check_map_server, daemon=True).start()

    app = DisplayApp(ros_online)
    if ros_online:
        # Kivy does not stop by itself when roslaunch asks the node to quit.
        rospy.on_shutdown(lambda: Clock.schedule_once(lambda dt: app.stop()))
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
