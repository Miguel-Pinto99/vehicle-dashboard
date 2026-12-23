"""Widgets of the Kivy dashboard."""

import time
from pathlib import Path

import rospy
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.video import Video as VideoProvider
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import (
    BooleanProperty,
    NumericProperty,
    ObjectProperty,
    StringProperty,
)
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy_garden.mapview import MapView
from kivymd.app import MDApp
from kivymd.uix.button import MDRectangleFlatButton
from kivymd.uix.dialog import MDDialog

from vehicle_dashboard.can_frames import UNKNOWN
from vehicle_dashboard.display_format import (
    GEAR_ICONS,
    ac_fan_label,
    ac_temperature_label,
    battery_icon,
    shown,
)
from vehicle_dashboard.msg import Can_msg, Warning_msg
from vehicle_dashboard.warning_rules import banner_text

RESOURCES_DIR = Path(__file__).resolve().parents[2] / "resources"

# Window size the layout was drawn for.
DESIGN_WIDTH = 1600
DESIGN_HEIGHT = 900

RED = [1.0, 0.0, 0.0, 0.6]


class MainScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.battery_percent = UNKNOWN
        self.odometer_km = None
        self.trip_start_km = None
        self.banner_busy = False
        self.speed_flash_busy = False
        self.low_battery_shown = False
        self.dialogs = {}
        self.sounds = {}
        Clock.schedule_once(self.start)

    def start(self, dt):
        self.app = MDApp.get_running_app()
        for name in ("banner_alert.mp3", "dialog_alert.mp3"):
            self.sounds[name] = SoundLoader.load(str(RESOURCES_DIR / "audio" / name))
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
        self.switch_screen(warn.reverse, "reverse", "right", "left")
        self.switch_screen(warn.proximidade, "proximity", "left", "right")

        if self.app.warnings_enabled:
            text = banner_text(warn.carregar, warn.porta, warn.cinto)
            if text and not self.banner_busy:
                self.banner_busy = True
                self.ids.banner_label.text = text
                Clock.schedule_once(self.flash_banner, 0.85)
                Clock.schedule_once(lambda dt: self.play("banner_alert.mp3"), 0.85)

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
            if self.battery_percent > 11:
                self.low_battery_shown = False

            if warn.limite_velocidade and not self.speed_flash_busy:
                self.speed_flash_busy = True
                Clock.schedule_once(self.flash_speed, 0.85)
                Clock.schedule_once(lambda dt: self.play("banner_alert.mp3"), 0.85)
            elif not warn.limite_velocidade:
                self.ids.speed_card.md_bg_color = self.app.theme_cls.divider_color

        if not (warn.carregar or warn.porta or warn.cinto):
            self.ids.banner_card.md_bg_color = self.app.theme_cls.divider_color
            self.ids.banner_label.text = ""

    def show_vehicle_state(self, msg):
        self.battery_percent = msg.autonomia_perc
        self.odometer_km = msg.contador_km

        ids = self.ids
        reverse = self.manager.get_screen("reverse").ids
        proximity = self.manager.get_screen("proximity").ids

        battery = shown(msg.autonomia_perc)
        ids.range_label.text = shown(msg.autonomia_km)
        ids.battery_label.text = battery
        ids.odometer_label.text = str(msg.contador_km)
        ids.speed_label.text = str(msg.velocidade)
        reverse.speed_label.text = str(msg.velocidade)
        reverse.battery_label.text = battery
        proximity.speed_label.text = str(msg.velocidade)
        proximity.battery_label.text = battery
        self.show_trip_distance()

        if msg.mudanca in GEAR_ICONS:
            ids.gear_icon.icon = GEAR_ICONS[msg.mudanca]
        proximity.gear_icon.icon = ids.gear_icon.icon

        icon = battery_icon(msg.autonomia_perc, msg.carregador)
        if icon:
            ids.battery_icon.icon = icon

        door_open = msg.porta_condutor or msg.porta_outras
        ids.door_icon.icon = "car-door" if door_open else ""
        lights_on = msg.medios or msg.maximos
        ids.lights_icon.icon = "car-parking-lights" if lights_on else ""
        ids.left_indicator_icon.icon = (
            "arrow-left-bold-outline" if msg.pisca_esq else ""
        )
        ids.right_indicator_icon.icon = (
            "arrow-right-bold-outline" if msg.pisca_dir else ""
        )
        wipers_on = msg.parabrisas_frente or msg.parabrisas_atras
        ids.wiper_icon.icon = "car-windshield-outline" if wipers_on else ""

        ids.ac_temperature_label.text = (
            ac_temperature_label(msg.temperatura_ac) or ids.ac_temperature_label.text
        )
        ids.ac_fan_label.text = (
            ac_fan_label(msg.intensidade_ac) or ids.ac_fan_label.text
        )
        ids.ac_max_icon.icon = "alpha-m-circle" if msg.btn_imax else ""
        ids.air_filter_icon.icon = "air-filter" if msg.btn_tmax else ""

    def switch_screen(self, active, screen, enter_direction, leave_direction):
        if active and self.manager.current == "main":
            self.manager.current = screen
            self.manager.transition.direction = enter_direction
        elif not active and self.manager.current == screen:
            self.manager.current = "main"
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
        self.play("dialog_alert.mp3")
        self.dialogs[key].open()

    def release_banner(self, dt):
        self.banner_busy = False

    def rearm_low_battery(self, dt):
        if self.battery_percent > 10:
            self.low_battery_shown = False

    def toggle_red(self, card):
        base = self.app.theme_cls.divider_color
        card.md_bg_color = RED if card.md_bg_color == base else base

    def flash_banner(self, dt):
        self.toggle_red(self.ids.banner_card)
        self.banner_busy = False

    def flash_speed(self, dt):
        self.toggle_red(self.ids.speed_card)
        self.speed_flash_busy = False

    def play(self, name):
        sound = self.sounds.get(name)
        if sound:
            sound.volume = 1
            sound.play()

    def restart_trip(self):
        """Reset the relative odometer."""
        if self.odometer_km is None:
            rospy.logwarn("No odometer value received yet: trip not reset")
            return
        self.trip_start_km = self.odometer_km
        self.show_trip_distance()

    def show_trip_distance(self):
        if self.trip_start_km is not None:
            self.ids.trip_label.text = str(self.odometer_km - self.trip_start_km)


class SettingsDrawer(BoxLayout):
    screen_manager = ObjectProperty()
    nav_drawer = ObjectProperty()


class ReverseScreen(Screen):
    pass


class ProximityScreen(Screen):
    pass


class Screens(ScreenManager):
    reverse_screen = ObjectProperty()
    main_screen = ObjectProperty()


class RootScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Clock.schedule_interval(self.update_clock, 0.5)

    def update_clock(self, dt):
        self.ids.time.title = time.asctime()


class TileMap(MapView):
    pass


class DashboardApp(MDApp):
    hours = time.asctime()
    warnings_enabled = BooleanProperty(True)
    tile_cache_dir = StringProperty(str(RESOURCES_DIR / "map_tiles"))
    scale = NumericProperty(1.0)

    def __init__(self, ros_online, **kwargs):
        super().__init__(**kwargs)
        self.ros_online = ros_online

    def video_source(self, name):
        """Path of a recorded clip, empty when Kivy cannot play video."""
        return str(RESOURCES_DIR / "video" / name) if VideoProvider else ""

    def build(self):
        self.digital_font = "fonts/digital-dream/digital-7.ttf"
        self.banner_font = "fonts/bebas/bebas-regular.ttf"

        Window.bind(size=self.update_scale)
        self.update_scale(Window, Window.size)
        Builder.load_file(str(RESOURCES_DIR / "kv" / "dashboard.kv"))

        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "BlueGray"

        return RootScreen()

    def update_scale(self, window, size):
        # The layout sizes suit a large screen; shrink them on smaller ones.
        width, height = size
        self.scale = min(1.0, width / DESIGN_WIDTH, height / DESIGN_HEIGHT)
